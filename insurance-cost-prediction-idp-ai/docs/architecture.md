# Architecture of the Insurance Cost Prediction & Company Profitability Analysis Project

## Overview
This document outlines the architecture of the "Insurance Cost Prediction & Company Profitability Analysis using IDP and AI Automation" project. The project aims to leverage Intelligent Document Processing (IDP) and AI automation to predict insurance costs and analyze company profitability.

## Components

### 1. Data Ingestion
- **Module**: `src/data/fetch_data.py`
- **Description**: Responsible for fetching and loading data from various sources, including APIs and databases. It handles raw data uploads and prepares them for processing.

### 2. Data Processing
- **Modules**:
  - `src/preprocessing/clean.py`: Contains functions for data cleaning and preprocessing.
  - `data/raw/`: Directory for storing raw uploaded documents.
  - `data/interim/`: Directory for intermediate processed data.
  - `data/processed/`: Directory for final cleaned and structured data.

### 3. Intelligent Document Processing (IDP)
- **Module**: `src/idp/ocr_pipeline.py`
- **Description**: Implements an OCR pipeline using AWS Textract to extract text and structured data from insurance documents. This module is crucial for converting unstructured data into a usable format.

### 4. Feature Engineering
- **Module**: `src/features/build_features.py`
- **Description**: Responsible for creating relevant features from the processed data that will be used in the predictive models.

### 5. Model Training
- **Module**: `src/models/train.py`
- **Description**: Contains the code for training machine learning models, focusing on risk scoring and profitability analysis. This module utilizes the features generated in the previous step.

### 6. API Development
- **Module**: `src/api/server.py`
- **Description**: Sets up a web server (using Flask or FastAPI) to serve model predictions via an API. This allows external applications to interact with the predictive models.

### 7. Utility Functions
- **Module**: `src/utils/helpers.py`
- **Description**: Includes utility functions that are used across different parts of the project, promoting code reusability and organization.

### 8. Automation Scripts
- **Script**: `scripts/run_pipeline.sh`
- **Description**: Automates the execution of the entire data processing and modeling pipeline, ensuring a streamlined workflow from data ingestion to prediction.

### 9. Testing
- **Module**: `tests/test_models.py`
- **Description**: Contains unit tests for the model training and prediction functions, ensuring the reliability and correctness of the code.

### 10. Deployment
- **Files**:
  - `deployment/Dockerfile`: Defines the Docker image for the application, specifying the environment and dependencies.
  - `deployment/k8s/deployment.yml`: Contains the Kubernetes deployment configuration for deploying the application in a container orchestration environment.

## Conclusion
This architecture provides a structured approach to developing the Insurance Cost Prediction & Company Profitability Analysis project. Each component is designed to work seamlessly with others, ensuring a robust and efficient workflow from data ingestion to model deployment.