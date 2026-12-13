import os
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from leaf_detection import predict_leaf

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

latest_sensor_data = {
    "device_id": "ESP32-FARM-01",
    "soil_moisture": "--",
    "temperature": "--",
    "humidity": "--",
    "updated_at": "Waiting for ESP32..."
}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    image_url = None
    error = None

    if request.method == "POST":
        file = request.files.get("leaf_image")
        if not file or file.filename == "":
            error = "Please select a leaf image."
        elif not allowed_file(file.filename):
            error = "Only PNG, JPG, JPEG files are allowed."
        else:
            filename = secure_filename(file.filename)
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            file.save(filepath)
            result = predict_leaf(filepath)

    return render_template("index.html", result=result, error=error, sensor=latest_sensor_data)

@app.route("/api/esp32/data", methods=["GET", "POST"])
def esp32_data():
    global latest_sensor_data
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form.to_dict()
        latest_sensor_data = {
            "device_id": data.get("device_id", "ESP32-FARM-01"),
            "soil_moisture": data.get("soil_moisture", "--"),
            "temperature": data.get("temperature", "--"),
            "humidity": data.get("humidity", "--"),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        return jsonify({"status": "success", "data": latest_sensor_data})
    return jsonify(latest_sensor_data)

@app.route("/api/esp32/predict", methods=["POST"])
def esp32_predict():
    file = request.files.get("image") or request.files.get("leaf_image")
    if not file:
        return jsonify({"error": "No image provided"}), 400
    filename = secure_filename(file.filename or "esp32_capture.jpg")
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    result = predict_leaf(filepath)
    return jsonify(result)

@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "KISAN AI"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)