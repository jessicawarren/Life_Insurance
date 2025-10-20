import pandas as pd
import requests
import os

def fetch_data_from_api(api_url):
    """Fetch data from a given API URL."""
    response = requests.get(api_url)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Error fetching data from API: {response.status_code}")

def load_raw_data(file_path):
    """Load raw data from a specified file path."""
    if os.path.exists(file_path):
        return pd.read_csv(file_path)
    else:
        raise FileNotFoundError(f"No such file: '{file_path}'")

def save_data_to_csv(data, file_path):
    """Save data to a CSV file."""
    data.to_csv(file_path, index=False)

def main():
    # Example usage
    api_url = "https://api.example.com/data"
    raw_data_file = "data/raw/raw_data.csv"
    processed_data_file = "data/processed/processed_data.csv"

    # Fetch data from API
    try:
        data = fetch_data_from_api(api_url)
        print("Data fetched successfully from API.")
    except Exception as e:
        print(e)

    # Load raw data
    try:
        raw_data = load_raw_data(raw_data_file)
        print("Raw data loaded successfully.")
    except FileNotFoundError as e:
        print(e)

    # Process and save data
    # Here you would include your data processing logic
    processed_data = pd.DataFrame(data)  # Example processing
    save_data_to_csv(processed_data, processed_data_file)
    print("Processed data saved successfully.")

if __name__ == "__main__":
    main()