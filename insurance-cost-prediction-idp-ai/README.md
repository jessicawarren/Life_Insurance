# Insurance Cost Prediction & Company Profitability Analysis (IDP + AWS Textract)

Overview
--------
End-to-end project that combines Intelligent Document Processing (IDP) with predictive modeling to:
- Extract insurance / medical document data using AWS Textract (S3 -> Textract).
- Monitor S3 for new DRG / medicine price info and alert via AWS SNS on significant price changes.
- Persist DRG / medicine price table and flag patients whose records mention affected items.
- Train a risk / cost prediction model from cleaned tabular data.

Main components
---------------
- src/idp/monitor_s3.py — S3 monitor that downloads new documents, runs Textract, parses DRG/medicine prices, compares with prior prices, writes table (CSV / DB) and publishes SNS alerts. Calls DB helpers to flag & update patients.
- src/utils/db_utils.py — Postgres helper functions: upsert drg_medicines, find matching patients, insert patient_risk_history and update patient risk_score.
- src/models/train.py — Training entrypoint for a RandomForestRegressor on cleaned_data.csv (see expected schema below).
- data/processed/ — runtime outputs: cleaned_data.csv, drg_medicines.csv, prices.json, trained_model.pkl
- .devcontainer/ — development container config for reproducible dev environment.

Expected cleaned_data.csv (brief)
---------------------------------
A cleaned, tabular dataset ready for training. Typical columns:
- policy_id (string)
- age (int), gender (encoded), smoker (0/1), bmi (float), blood_pressure (float)
- pre_existing_conditions_count (int) or one-hot columns
- occupation_risk (numeric), coverage_amount (float), claim_history_count (int)
- doctor_notes_embedding_0..K (numeric) — text embeddings or TF-IDF features
- target (float) — risk_score (0-1) or expected_payout

Security & privacy
------------------
- Remove or hash PII (names, SSNs) before training or storing in S3/DB.
- Store AWS credentials, DB passwords, and tokens in secrets manager or environment variables — do not commit them.
- Limit IAM roles/permissions for Textract, S3 and SNS to the minimum required.

Requirements
------------
- Python 3.10+ (devcontainer already set up)
- Packages: boto3, pandas, scikit-learn, psycopg2-binary, joblib, etc. See `requirements.txt`.
- AWS account with Textract, S3, and SNS permissions (or an instance role).
- PostgreSQL database for patient/drg tables (can be local in devcontainer or hosted).

Important environment variables
-------------------------------
- AWS: standard AWS env vars (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION) or instance role.
- S3_BUCKET — bucket name to monitor (default configured in monitor_s3.py)
- S3_PREFIXES — comma-separated prefixes to check (e.g., `policy_docs/,drg_reports/,medicines/`)
- SNS_TOPIC_ARN — SNS topic ARN to publish alerts
- PRICE_INCREASE_THRESHOLD_PCT — percent increase to trigger alerts (default 10.0)
- Postgres: PG_HOST, PG_PORT, PG_DATABASE, PG_USER, PG_PASSWORD

Devcontainer
------------
Open the workspace in VS Code and choose "Reopen in Container". The devcontainer uses:
- .devcontainer/devcontainer.json
- Dockerfile referenced by devcontainer.json
postCreateCommand installs requirements.

Quick run (monitor)
-------------------
1. Ensure env vars are set in your shell or the container.
2. Run monitor once:
   $ python3 src/idp/monitor_s3.py
3. Monitor will:
   - list new S3 objects under configured prefixes
   - run Textract on each new file
   - parse DRG/medicine price pairs
   - compare with prior price map (stored in S3 state key) and send SNS alerts if threshold is breached
   - write data/processed/drg_medicines.csv and upsert drg_medicines table
   - flag and update matched patient risk scores in DB (patient_risk_history entries added)

Quick run (train model)
-----------------------
1. Prepare cleaned dataset:
   data/processed/cleaned_data.csv
2. Run training:
   $ python3 src/models/train.py
3. Outputs:
   - models/trained_model.pkl (joblib)

Database schema recommendations
------------------------------
Suggested tables (adjust names/types to your schema):
- drg_medicines(item_name TEXT PRIMARY KEY, latest_price NUMERIC, last_seen TIMESTAMP)
- patients(id SERIAL PRIMARY KEY, policy_id TEXT, risk_score NUMERIC DEFAULT 0.0, medications TEXT, diagnoses TEXT, risk_score_last_updated TIMESTAMP)
- patient_risk_history(id SERIAL PRIMARY KEY, patient_id INT REFERENCES patients(id), previous_risk_score NUMERIC, new_risk_score NUMERIC, change_date TIMESTAMP, reason TEXT)

Extending & production notes
----------------------------
- Replace simple regex parsing with table-based parsing for highly structured DRG / price reports.
- Consider asynchronous Textract Jobs (StartDocumentAnalysis) for large documents and SQS callback processing.
- Use parameterized configuration and secrets manager for credentials.
- Add unit tests for parsing, DB utils and monitor logic (tests/).
- Add deployment automation: Lambda/ECS for monitors, CloudWatch events for scheduled checks.

Troubleshooting / helpful commands
---------------------------------
- Test Textract on a local file:
  $ python3 -c "from src.idp.monitor_s3 import extract_text_from_bytes; print(extract_text_from_bytes(open('path/to/doc.pdf','rb').read())[0][:500])"
- Inspect S3 keys:
  $ aws s3 ls s3://your-bucket/your-prefix/ --recursive

Contributing
------------
Fork, create branches per feature, and open PRs. Keep secrets out of commits.

