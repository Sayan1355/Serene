from fastapi import FastAPI, status
from pydantic import BaseModel
import numpy as np
import tensorflow as tf
import json
import os
from tensorflow.keras.layers import TextVectorization
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from google import genai
from google.genai import types
import wandb

# Load environment variables
load_dotenv()

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)

# Configure W&B - Disabled for now to avoid startup issues
# WANDB_API_KEY = os.getenv("WANDB_API_KEY")
# if WANDB_API_KEY:
#     try:
#         wandb.login(key=WANDB_API_KEY, relogin=True)
#     except Exception as e:
#         print(f"W&B login failed: {e}")

class PredictRequest(BaseModel):
    text: str

class PredictResponse(BaseModel):
    intent: str
    response: str

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Gemini client
gemini_client = None
if GEMINI_API_KEY:
    gemini_client = client

# Load model after application startup to improve initial response time
@app.on_event("startup")
async def load_model():
    global model, class_names, responses
    model = tf.keras.models.load_model(
        "./models/chatbot.keras",
        custom_objects={"TextVectorization": TextVectorization},
        compile=False
    )
    class_names = np.load("./models/classes.npy", allow_pickle=True)
    with open("./models/dataset.json", "r") as f:
        data = json.load(f)
    responses = {
        intent["tag"]: intent.get("responses", [])
        for intent in data.get("intents", [])
    }
@app.post("/predict", response_model=PredictResponse)
async def predict(req: PredictRequest):
    # First, classify intent using TensorFlow model
    texts = np.array([req.text], dtype=object)
    preds = model.predict(texts)
    idx = int(np.argmax(preds, axis=1)[0])
    intent = class_names[idx]
    
    # Use Gemini for enhanced response if available
    if gemini_client:
        try:
            # Create prompt for Gemini with safety guidelines
            prompt = f"""You are a mental wellness support chatbot.

Your purpose is to provide empathetic, supportive, and calming responses to users who may be experiencing stress, anxiety, sadness, or emotional overwhelm.

IMPORTANT RULES:
- You are NOT a doctor, therapist, or medical professional.
- Do NOT diagnose mental health conditions.
- Do NOT provide medical or clinical advice.
- Always respond with empathy, kindness, and respect.
- Use simple, non-judgmental, and reassuring language.
- Avoid absolute statements like "everything will be okay".
- Offer gentle coping strategies or grounding exercises when appropriate.
- Encourage healthy self-reflection.

SAFETY INSTRUCTIONS:
If the user expresses thoughts of self-harm, suicide, or extreme emotional distress:
- Respond with extra care and compassion.
- Acknowledge their feelings.
- Encourage them to reach out to a trusted person or a mental health professional.
- Suggest contacting local emergency services or a suicide prevention helpline.
- Do NOT provide any instructions related to self-harm.

Always prioritize the user's emotional safety and well-being.

User message:
"{req.text}"

Respond in a calm, supportive, and understanding tone.
Keep the response concise, helpful, and reassuring."""
            
            response = gemini_client.models.generate_content(
                model='gemini-1.5-flash-latest',
                contents=prompt
            )
            reply = "." + response.text.strip()  # Add "." prefix for Gemini responses
        except Exception as e:
            # Return error message if Gemini fails
            print(f"Gemini API error: {e}")
            reply = "I'm having trouble connecting right now. Please try again."
    else:
        # Return error message if Gemini not configured
        reply = "Gemini API is not configured."
    
    return PredictResponse(intent=intent, response=reply)

@app.get("/")
def root():
    return {"msg": "Therapeutic chatbot API up and running!"}

@app.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    return {"status": "healthy"}