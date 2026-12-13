import random
import time
import urllib.request
import json

URL = "http://127.0.0.1:5000/api/esp32/data"

def generate_reading():
    return {
    
        "device_id": "KISAN-SIM-01",
        "soil_moisture": round(random.uniform(42.0, 72.0), 1),
        "temperature": round(random.uniform(24.5, 33.5), 1),
        "humidity": round(random.uniform(55.0, 82.0), 1),
    }

def send_reading(payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, resp.read().decode("utf-8", errors="ignore")

if __name__ == "__main__":
    print("Starting KISAN AI sensor simulator (Ctrl+C to stop)...")
    while True:
        reading = generate_reading()
        try:
            status, body = send_reading(reading)
            print(f"Sent {reading} -> HTTP {status}")
        except Exception as e:
            print(f"Error sending reading: {e}")
        time.sleep(5)
