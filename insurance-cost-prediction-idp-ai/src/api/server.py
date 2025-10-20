from fastapi import FastAPI
from pydantic import BaseModel
import joblib

# Load the trained model
model = joblib.load("src/models/trained_model.pkl")

app = FastAPI()

class InsuranceData(BaseModel):
    feature1: float
    feature2: float
    feature3: float
    # Add more features as required

@app.post("/predict")
def predict(data: InsuranceData):
    input_data = [[data.feature1, data.feature2, data.feature3]]
    prediction = model.predict(input_data)
    return {"prediction": prediction[0]}

@app.get("/")
def read_root():
    return {"message": "Welcome to the Insurance Cost Prediction API!"}