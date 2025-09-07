from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import requests
import os
from dotenv import load_dotenv
from fastapi.responses import JSONResponse
from openai import OpenAI
from pydantic import BaseModel

# Load environment variables
load_dotenv()

# Create FastAPI app (ONE time)
app = FastAPI()

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# Pydantic model for chat input
class Message(BaseModel):
    message: str

# Initialize OpenAI client
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.post("/chat-gpt")
async def chat_gpt(msg: Message):
    try:
        # Real GPT response (you can replace with mock if needed)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": msg.message}],
        )
        reply = response.choices[0].message.content
        return {"reply": reply}
    except Exception as e:
        return {"reply": f"Error: {str(e)}"}


# Simple rules-based crop recommendation
def recommend_crop(weather_data):
    temp = weather_data["main"]["temp"]
    rain = weather_data.get("rain", {}).get("1h", 0)

    if temp > 25 and rain > 10:
        return ["Maize", "Sugarcane", "Rice"]
    elif temp > 20 and rain < 10:
        return ["Wheat", "Barley", "Millet"]
    else:
        return ["Beans", "Sorghum", "Groundnut"]


# Summarize recommendations using OpenAI
def summarize_recommendations(crops):
    try:
        prompt = f"Summarize the following crop recommendations for a farmer: {crops}"
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            timeout=15
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI summarization failed: {str(e)}"


@app.get("/recommend/{city}")
def get_recommendation(city: str):
    if not OPENWEATHER_API_KEY:
        return JSONResponse(
            status_code=500,
            content={"error": "Missing OpenWeather API key"}
        )

    weather_url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&units=metric&appid={OPENWEATHER_API_KEY}"
    try:
        weather_response = requests.get(weather_url, timeout=10).json()
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Weather API request failed: {str(e)}"}
        )

    if weather_response.get("cod") != 200:
        return JSONResponse(
            status_code=404,
            content={"error": f"City '{city}' not found", "details": weather_response}
        )

    crops = recommend_crop(weather_response)
    summary = summarize_recommendations(crops)

    return {
        "city": city,
        "weather": weather_response,
        "recommended_crops": crops,
        "summary": summary
    }
    
    
