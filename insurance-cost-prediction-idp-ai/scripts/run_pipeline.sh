#!/bin/bash

# This script automates the execution of the data processing and modeling pipeline for the Insurance Cost Prediction & Company Profitability Analysis project.

# Step 1: Fetch the data
echo "Fetching data..."
python src/data/fetch_data.py

# Step 2: Clean and preprocess the data
echo "Cleaning and preprocessing the data..."
python src/preprocessing/clean.py

# Step 3: Run the OCR pipeline to extract text from documents
echo "Running OCR pipeline..."
python src/idp/ocr_pipeline.py

# Step 4: Build features for the model
echo "Building features..."
python src/features/build_features.py

# Step 5: Train the model
echo "Training the model..."
python src/models/train.py

# Step 6: Start the API server
echo "Starting the API server..."
python src/api/server.py &

echo "Pipeline execution completed."