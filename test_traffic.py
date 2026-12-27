import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TOMTOM_API_KEY")

lat = 16.5062
lon = 80.6480

url = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"

params = {
    "key": API_KEY,
    "point": f"{lat},{lon}",
    "unit": "kmph"
}

response = requests.get(url, params=params, timeout=10)

print("Status:", response.status_code)

if response.ok:
    data = response.json()["flowSegmentData"]

    print("Current speed:", data["currentSpeed"], "km/h")
    print("Free-flow speed:", data["freeFlowSpeed"], "km/h")
    print("Current travel time:", data["currentTravelTime"], "seconds")
    print("Free-flow travel time:", data["freeFlowTravelTime"], "seconds")
    print("Confidence:", data["confidence"])
    print("Road closure:", data["roadClosure"])

else:
    print(response.text)