from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error
import pandas as pd
import joblib

def train_model(data_path, model_path):
    """
    Train a regression model on cleaned insurance data and save the trained model.

    Notes / Expectations:
    - Input CSV (cleaned_data.csv) should be a cleaned, tabular dataset ready for modeling.
      Typical columns:
        - policy_id (string) — unique id (can be dropped before training)
        - age (int), gender (encoded), smoker (0/1), bmi (float), blood_pressure (float)
        - pre_existing_conditions_count (int) or one-hot condition columns
        - occupation_risk (numeric), coverage_amount (float), claim_history_count (int)
        - doctor_notes_embedding_0..K (numeric) — text embeddings or TF-IDF features
        - target (float) — target variable (e.g., risk_score 0-1 or expected_payout)

    - Preprocessing expectations (done before calling this function):
        - No free-form text columns (convert doctor notes to numeric features)
        - Categorical columns encoded (one-hot / ordinal)
        - Missing values handled (impute or drop)
        - Feature scaling if required by downstream models (this function does not scale)

    - Modeling details:
        - Default model: RandomForestRegressor(n_estimators=100, random_state=42)
        - Train/test split: test_size=0.2, random_state=42 (adjustable)
        - Evaluation: mean squared error printed to stdout

    - Output:
        - Trained model is saved to model_path using joblib.dump

    - Notes on privacy/security:
        - Remove or hash PII from the dataset before training (names, SSNs, etc.)
        - Ensure secure storage of models and sensitive data (access controls, encryption)

    - How to adapt:
        - Change the target column name in the code if you use a different name
        - Add preprocessing (scaling, feature selection) before training for improved results
        - Swap or tune the estimator for better performance (e.g., XGBoost, hyperparameter search)
    """
    # Load the dataset
    data = pd.read_csv(data_path)
    
    # Assume the target variable is 'target' and features are all other columns
    X = data.drop(columns=['target'])
    y = data['target']
    
    # Split the data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Initialize the model
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    
    # Train the model
    model.fit(X_train, y_train)
    
    # Make predictions
    predictions = model.predict(X_test)
    
    # Evaluate the model
    mse = mean_squared_error(y_test, predictions)
    print(f'Mean Squared Error: {mse}')
    
    # Save the trained model
    joblib.dump(model, model_path)

if __name__ == "__main__":
    train_model('data/processed/cleaned_data.csv', 'models/trained_model.pkl')