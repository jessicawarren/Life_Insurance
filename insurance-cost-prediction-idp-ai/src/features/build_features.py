def create_features(data):
    """
    Create relevant features for the predictive models from the input data.

    Parameters:
    data (DataFrame): The input data from which features will be engineered.

    Returns:
    DataFrame: A DataFrame containing the engineered features.
    """
    # Example feature engineering steps
    data['age'] = 2023 - data['year_of_birth']
    data['is_high_risk'] = (data['risk_score'] > 7).astype(int)
    data['premium_per_age'] = data['premium'] / data['age']

    # Add more feature engineering as needed
    # ...

    return data

if __name__ == "__main__":
    import pandas as pd

    # Load data (this should be replaced with actual data loading logic)
    sample_data = pd.DataFrame({
        'year_of_birth': [1980, 1990, 2000],
        'risk_score': [5, 8, 6],
        'premium': [1000, 1500, 1200]
    })

    # Create features
    features = create_features(sample_data)
    print(features)