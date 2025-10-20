"""
Database helper utilities (PostgreSQL).
Functions:
- get_db_conn: reads connection info from env vars
- upsert_drg_medicines(df): upserts the DataFrame of items into drg_medicines table
- flag_and_update_patients(items_list, increase_points): find patients with matching meds/diagnoses,
  record prior risk into patient_risk_history, update patients.risk_score and risk_score_last_updated.
Notes:
- Adapt table/column names to your schema. This code uses simple ILIKE queries for string matching.
- Requires psycopg2 and pandas.
"""
import os
import logging
from datetime import datetime
import psycopg2
from psycopg2.extras import execute_values

logger = logging.getLogger("db_utils")


def get_db_conn():
    return psycopg2.connect(
        host=os.environ.get("PG_HOST", "localhost"),
        port=int(os.environ.get("PG_PORT", 5432)),
        dbname=os.environ.get("PG_DATABASE", "insurance"),
        user=os.environ.get("PG_USER", "postgres"),
        password=os.environ.get("PG_PASSWORD", ""),
    )


def upsert_drg_medicines(df):
    """
    Upsert DataFrame with columns ['item_name', 'latest_price', 'last_seen'] into drg_medicines table.
    Schema (recommended):
      CREATE TABLE IF NOT EXISTS drg_medicines (
        item_name TEXT PRIMARY KEY,
        latest_price NUMERIC,
        last_seen TIMESTAMP
      );
    """
    records = []
    for _, row in df.iterrows():
        records.append((row["item_name"], float(row["latest_price"]), row["last_seen"]))

    with get_db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS drg_medicines (
                item_name TEXT PRIMARY KEY,
                latest_price NUMERIC,
                last_seen TIMESTAMP
            );
            """)
            sql = """
            INSERT INTO drg_medicines (item_name, latest_price, last_seen)
            VALUES %s
            ON CONFLICT (item_name) DO UPDATE SET
              latest_price = EXCLUDED.latest_price,
              last_seen = EXCLUDED.last_seen;
            """
            execute_values(cur, sql, records)
        conn.commit()
    logger.info("Upserted %d drg/medicine records", len(records))


def flag_and_update_patients(items_list, increase_points=0.1):
    """
    For each item in items_list, find patients whose medications or diagnoses mention the item (ILIKE).
    For matched patients:
      - insert a row into patient_risk_history(patient_id, previous_risk_score, new_risk_score, change_date, reason)
      - update patients.risk_score = least(1.0, risk_score + increase_points) and set risk_score_last_updated = now()

    Recommended schema:
      patients(id SERIAL PRIMARY KEY, policy_id TEXT, risk_score NUMERIC DEFAULT 0.0,
               medications TEXT, diagnoses TEXT, risk_score_last_updated TIMESTAMP)
      patient_risk_history(id SERIAL PRIMARY KEY, patient_id INT REFERENCES patients(id),
               previous_risk_score NUMERIC, new_risk_score NUMERIC, change_date TIMESTAMP, reason TEXT)
    """
    reason = "Price-driven risk increase for matching DRG/medicine"
    now = datetime.utcnow()
    with get_db_conn() as conn:
        with conn.cursor() as cur:
            # ensure history table exists
            cur.execute("""
            CREATE TABLE IF NOT EXISTS patient_risk_history (
                id SERIAL PRIMARY KEY,
                patient_id INT,
                previous_risk_score NUMERIC,
                new_risk_score NUMERIC,
                change_date TIMESTAMP,
                reason TEXT
            );
            """)
            conn.commit()

            # collect patient ids to update
            matched_patient_ids = set()
            for item in items_list:
                pattern = f"%{item}%"
                cur.execute("""
                SELECT id, risk_score FROM patients
                WHERE (medications ILIKE %s) OR (diagnoses ILIKE %s)
                """, (pattern, pattern))
                for pid, prev_score in cur.fetchall():
                    matched_patient_ids.add((pid, float(prev_score or 0.0)))

            if not matched_patient_ids:
                logger.info("No patients matched items")
                return

            # insert history and update patients
            for pid, prev_score in matched_patient_ids:
                new_score = min(1.0, prev_score + float(increase_points))
                cur.execute("""
                INSERT INTO patient_risk_history (patient_id, previous_risk_score, new_risk_score, change_date, reason)
                VALUES (%s, %s, %s, %s, %s)
                """, (pid, prev_score, new_score, now, reason))
                cur.execute("""
                UPDATE patients SET risk_score = %s, risk_score_last_updated = %s WHERE id = %s
                """, (new_score, now, pid))
            conn.commit()
    logger.info("Updated %d patient(s) risk scores", len(matched_patient_ids))