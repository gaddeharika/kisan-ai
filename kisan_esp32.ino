#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>

#define DHTPIN 4
#define DHTTYPE DHT22
#define SOIL_PIN 34     

const char* WIFI_SSID = "Airtel_Radha Kumar";
const char* WIFI_PASSWORD = "31291290581";

// Codespace port 5000 Public URL ikkada paste cheyyi: https://<codespace-name>-5000.app.github.dev/api/esp32/data
const char* SERVER_URL = "https://YOUR_CODESPACE_URL-5000.app.github.dev/api/esp32/data";
const char* DEVICE_ID = "KISAN-ESP32-01";

DHT dht(DHTPIN, DHTTYPE);
unsigned long lastSend = 0;
const unsigned long SEND_INTERVAL_MS = 5000;

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  Serial.print("Connecting to WiFi");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi Connected! IP: " + WiFi.localIP().toString());
}

float readSoilMoisturePercent() {
  int raw = analogRead(SOIL_PIN); // ESP32 12-bit: 0 to 4095
  float pct = map(raw, 3500, 1300, 0, 100);
  if (pct < 0) pct = 0;
  if (pct > 100) pct = 100;
  return pct;
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  connectWiFi();
}

void loop() {
  connectWiFi();

  if (millis() - lastSend >= SEND_INTERVAL_MS) {
    lastSend = millis();

    float humidity = dht.readHumidity();
    float temperature = dht.readTemperature();
    float soilMoisture = readSoilMoisturePercent();

    if (isnan(humidity) || isnan(temperature)) {
      Serial.println("Failed to read from DHT sensor");
      return;
    }

    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;
      http.begin(SERVER_URL);
      http.addHeader("Content-Type", "application/json");

      String payload = "{\"device_id\":\"" + String(DEVICE_ID) +
                       "\",\"soil_moisture\":" + String(soilMoisture, 1) +
                       ",\"temperature\":" + String(temperature, 1) +
                       ",\"humidity\":" + String(humidity, 1) + "}";

      int httpCode = http.POST(payload);
      String response = http.getString();
      Serial.printf("POST %d -> %s\n", httpCode, response.c_str());
      http.end();
    }
  }
}
