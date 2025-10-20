"""
S3 -> Textract monitor that:
- checks configured S3 prefixes for new files
- runs Textract to extract text/tables
- parses DRGs / medicine names and prices
- compares to prior prices, writes a CSV table and a prices.json
- sends SNS alerts when price increases exceed threshold
- calls DB helpers to upsert drg/medicine table and to flag & update patients

Assumptions:
- AWS credentials / role available in the environment or instance profile
- PostgreSQL credentials available via env vars (used by db_utils)
- Small documents processed synchronously via textract.analyze_document
"""
import os
import re
import json
import logging
from io import BytesIO
from datetime import datetime
import boto3
import pandas as pd

from ..utils import db_utils  # local helper module (see db_utils.py)

# Configuration (tweak as needed)
S3_BUCKET = os.environ.get("S3_BUCKET", "my-insurance-bucket")
S3_PREFIXES = os.environ.get("S3_PREFIXES", "policy_docs/,drg_reports/,medicines/").split(",")
PROCESSED_STATE = "state/processed_keys.json"
PRICES_STATE = "state/prices.json"
LOCAL_PRICES_PATH = "data/processed/prices.json"
OUTPUT_TABLE_CSV = "data/processed/drg_medicines.csv"
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", None)  # required to send alerts
PRICE_INCREASE_THRESHOLD_PCT = float(os.environ.get("PRICE_INCREASE_THRESHOLD_PCT", "10.0"))  # percent

# clients
s3 = boto3.client("s3")
textract = boto3.client("textract")
sns = boto3.client("sns")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("monitor_s3")


def _load_json_from_s3(key, default):
    try:
        resp = s3.get_object(Bucket=S3_BUCKET, Key=key)
        return json.loads(resp["Body"].read())
    except s3.exceptions.NoSuchKey:
        return default
    except Exception as e:
        logger.warning("Failed to load %s from S3: %s", key, e)
        return default


def _save_json_to_s3(key, obj):
    s3.put_object(Bucket=S3_BUCKET, Key=key, Body=json.dumps(obj, default=str).encode("utf-8"))


def list_new_objects():
    processed = _load_json_from_s3(PROCESSED_STATE, [])
    processed_set = set(processed)
    new_keys = []
    for prefix in S3_PREFIXES:
        paginator = s3.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=S3_BUCKET, Prefix=prefix):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if key not in processed_set:
                    new_keys.append(key)
    return new_keys, processed


def download_object_bytes(key):
    resp = s3.get_object(Bucket=S3_BUCKET, Key=key)
    return resp["Body"].read()


def extract_text_from_bytes(file_bytes):
    """
    Uses Textract synchronous analyze_document. Returns concatenated text and extracted table/form text segments.
    """
    try:
        resp = textract.analyze_document(Document={"Bytes": file_bytes}, FeatureTypes=["TABLES", "FORMS"])
    except Exception as e:
        # fallback to detect_document_text for very simple extraction
        logger.info("analyze_document failed, falling back to detect_document_text: %s", e)
        resp = textract.detect_document_text(Document={"Bytes": file_bytes})
        # normalize to same schema
        blocks = resp.get("Blocks", [])
        text = " ".join([b.get("Text", "") for b in blocks if b.get("BlockType") == "LINE"])
        return text, blocks

    blocks = resp.get("Blocks", [])
    # Helper to gather text from blocks
    block_map = {b["Id"]: b for b in blocks}
    def get_text_from_block(block):
        text = ""
        for rel in block.get("Relationships", []) if block.get("Relationships") else []:
            if rel["Type"] == "CHILD":
                for cid in rel["Ids"]:
                    child = block_map.get(cid)
                    if child and child["BlockType"] == "WORD":
                        text += child.get("Text", "") + " "
                    if child and child["BlockType"] == "LINE":
                        text += child.get("Text", "") + " "
        return text.strip()

    lines = [get_text_from_block(b) for b in blocks if b["BlockType"] == "KEY_VALUE_SET" or b["BlockType"] == "LINE"]
    full_text = "\n".join([l for l in lines if l])
    return full_text, blocks


def parse_prices_from_text(text):
    """
    Parse potential (medicine/drg, price) pairs from free text.
    Strategy:
     - look for currency symbols or words like 'price', 'cost', 'unit price', 'amount'
     - regex to capture 'NAME ... $123.45' or 'NAME - 123.45 USD'
    Returns dict: {normalized_name: latest_price}
    """
    results = {}
    # common currency patterns
    price_patterns = [
        r"(?P<name>[A-Za-z0-9\-\s\/,&()]{3,80})\s+[$](?P<price>[0-9]{1,3}(?:[,0-9]*)?(?:\.[0-9]{1,2})?)",
        r"(?P<name>[A-Za-z0-9\-\s\/,&()]{3,80})\s+(?P<price>[0-9]{1,6}(?:\.[0-9]{1,2})?)\s*(?:USD|usd|dollars|EUR|€|£)?",
        r"(?P<price>[$]?[0-9]{1,3}(?:[,0-9]*)?(?:\.[0-9]{1,2})?)\s*[:\-]\s*(?P<name>[A-Za-z0-9\-\s\/,&()]{3,80})",
    ]
    # split text into candidate lines
    for line in text.splitlines():
        if not re.search(r"\$|price|cost|unit price|amount|USD|dollars|EUR", line, flags=re.I):
            continue
        for pat in price_patterns:
            m = re.search(pat, line)
            if m:
                name = m.groupdict().get("name", "").strip()
                price_raw = m.groupdict().get("price", "").replace(",", "").replace("$", "").strip()
                try:
                    price = float(price_raw)
                except:
                    continue
                if name:
                    norm = re.sub(r"\s+", " ", name).strip()
                    results[norm] = price
                    break
    return results


def compare_and_alert(new_prices, old_prices, threshold_pct=PRICE_INCREASE_THRESHOLD_PCT):
    """Compare new_prices dict vs old_prices dict. Send SNS alert for increases above threshold_pct."""
    alerts = []
    for name, new_price in new_prices.items():
        old_price = old_prices.get(name)
        if old_price is None:
            # treat as new item; optionally alert
            continue
        if old_price <= 0:
            continue
        pct = (new_price - old_price) / old_price * 100.0
        if pct >= threshold_pct:
            alerts.append({"name": name, "old_price": old_price, "new_price": new_price, "pct": pct})
    if alerts and SNS_TOPIC_ARN:
        message = "Price increase alerts:\n" + "\n".join([f"{a['name']}: {a['old_price']} -> {a['new_price']} ({a['pct']:.1f}%)" for a in alerts])
        sns.publish(TopicArn=SNS_TOPIC_ARN, Subject="DRG/Medicine Price Increase Alert", Message=message)
        logger.info("Published SNS alert for %d items", len(alerts))
    return alerts


def append_to_processed(processed_list, new_keys):
    processed_list.extend(new_keys)
    _save_json_to_s3(PROCESSED_STATE, processed_list)


def save_local_prices(prices):
    os.makedirs(os.path.dirname(LOCAL_PRICES_PATH), exist_ok=True)
    with open(LOCAL_PRICES_PATH, "w") as f:
        json.dump(prices, f, indent=2, default=str)


def main_loop():
    """
    Run a single pass:
     - find new S3 objects
     - for each: extract text, parse prices, update price map
     - compare with previous prices to create alerts
     - write CSV table and push to DB, then flag patients
    """
    logger.info("Starting monitor pass")
    new_keys, processed = list_new_objects()
    if not new_keys:
        logger.info("No new objects found")
        return

    logger.info("Found %d new objects", len(new_keys))

    # load old prices from S3 or local fallback
    old_prices = _load_json_from_s3(PRICES_STATE, {})
    aggregated_new_prices = dict(old_prices)  # start with old

    processed_keys = list(processed)
    for key in new_keys:
        logger.info("Processing %s", key)
        try:
            data = download_object_bytes(key)
            text, blocks = extract_text_from_bytes(data)
            parsed = parse_prices_from_text(text)
            # merge parsed: overwrite or take latest
            for k, v in parsed.items():
                aggregated_new_prices[k] = v
        except Exception as e:
            logger.exception("Failed processing %s: %s", key, e)
        processed_keys.append(key)

    # compare and alert
    alerts = compare_and_alert(aggregated_new_prices, old_prices)
    if alerts:
        logger.info("Alerts generated for %d items", len(alerts))

    # save states
    _save_json_to_s3(PRICES_STATE, aggregated_new_prices)
    _save_json_to_s3(PROCESSED_STATE, processed_keys)
    save_local_prices(aggregated_new_prices)

    # create CSV table
    rows = []
    now = datetime.utcnow().isoformat()
    for name, price in aggregated_new_prices.items():
        rows.append({"item_name": name, "latest_price": price, "last_seen": now})
    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(OUTPUT_TABLE_CSV), exist_ok=True)
    df.to_csv(OUTPUT_TABLE_CSV, index=False)
    logger.info("Wrote DRG/medicine table to %s", OUTPUT_TABLE_CSV)

    # Upsert into DB table drg_medicines and flag patients
    try:
        db_utils.upsert_drg_medicines(df)
        item_names = df["item_name"].tolist()
        # increase patients' risk score by a fixed delta (or percent) for matches
        db_utils.flag_and_update_patients(item_names, increase_points=0.1)  # increase risk_score by +0.1 (example)
        logger.info("DB upsert and patient flagging complete")
    except Exception as e:
        logger.exception("DB operations failed: %s", e)


if __name__ == "__main__":
    main_loop()