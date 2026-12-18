
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoJson.h>
#include "secrets.h"

// ================= PIN CONFIGURATION =================

#define LED1 18
#define LED2 19
#define LED3 21

// ================= WEB SERVER =================

WebServer server(80);

bool serverStarted = false;
unsigned long lastWifiAttempt = 0;

// ================= WIFI CONNECTION =================

bool connectToNetwork(const char* ssid,
                      const char* password,
                      const char* networkName) {

  if (ssid == nullptr || strlen(ssid) == 0 ||
      strcmp(ssid, "YOUR_HOME_WIFI_NAME") == 0 ||
      strcmp(ssid, "YOUR_HOTSPOT_NAME") == 0) {
    return false;
  }

  Serial.print("Connecting to ");
  Serial.println(networkName);

  WiFi.begin(ssid, password);

  unsigned long startTime = millis();

  while (WiFi.status() != WL_CONNECTED &&
         millis() - startTime < 20000) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("WiFi Connected Successfully!");
    Serial.print("Connected Network: ");
    Serial.println(networkName);
    Serial.print("ESP32 IP Address: ");
    Serial.println(WiFi.localIP());
    return true;
  }

  Serial.print("Failed to connect to ");
  Serial.println(networkName);

  WiFi.disconnect();
  delay(500);

  return false;
}

bool connectWiFi() {

  WiFi.mode(WIFI_STA);

  if (connectToNetwork(
        WIFI_HOME_SSID,
        WIFI_HOME_PASSWORD,
        "Home WiFi")) {
    return true;
  }

  if (connectToNetwork(
        WIFI_HOTSPOT_SSID,
        WIFI_HOTSPOT_PASSWORD,
        "Mobile Hotspot")) {
    return true;
  }

  Serial.println("No WiFi network available.");
  return false;
}

// ================= AUTHENTICATION =================

bool isAuthorized() {

  String receivedToken = server.header("X-ESP32-TOKEN");

  if (receivedToken == String(ESP32_AUTH_TOKEN)) {
    return true;
  }

  return false;
}

// ================= HEALTH CHECK =================

void handleHealth() {

  StaticJsonDocument<256> doc;

  doc["ok"] = true;
  doc["status"] = "online";
  doc["ip"] = WiFi.localIP().toString();

  doc["led1"] = digitalRead(LED1);
  doc["led2"] = digitalRead(LED2);
  doc["led3"] = digitalRead(LED3);

  String response;
  serializeJson(doc, response);

  server.send(200, "application/json", response);
}

// ================= RELAY / LED CONTROL =================

void handleRelay() {

  if (!isAuthorized()) {
    server.send(
      401,
      "application/json",
      "{\"ok\":false,\"error\":\"Unauthorized\"}"
    );
    return;
  }

  StaticJsonDocument<200> doc;

  DeserializationError error =
      deserializeJson(doc, server.arg("plain"));

  if (error) {
    server.send(
      400,
      "application/json",
      "{\"ok\":false,\"error\":\"Invalid JSON\"}"
    );
    return;
  }

  int relay = doc["relay"] | 0;
  String state = doc["state"] | "";

  if (relay < 1 || relay > 3) {
    server.send(
      400,
      "application/json",
      "{\"ok\":false,\"error\":\"Invalid relay number\"}"
    );
    return;
  }

  state.toUpperCase();

  if (state != "ON" && state != "OFF") {
    server.send(
      400,
      "application/json",
      "{\"ok\":false,\"error\":\"Invalid state\"}"
    );
    return;
  }

  int pin;

  switch (relay) {
    case 1:
      pin = LED1;
      break;

    case 2:
      pin = LED2;
      break;

    case 3:
      pin = LED3;
      break;

    default:
      return;
  }

  digitalWrite(pin, state == "ON" ? HIGH : LOW);

  Serial.print("LED ");
  Serial.print(relay);
  Serial.print(" -> ");
  Serial.println(state);

  StaticJsonDocument<128> responseDoc;

  responseDoc["ok"] = true;
  responseDoc["relay"] = relay;
  responseDoc["state"] = state;

  String response;
  serializeJson(responseDoc, response);

  server.send(200, "application/json", response);
}

// ================= TURN ALL OFF =================

void handleAllOff() {

  if (!isAuthorized()) {
    server.send(
      401,
      "application/json",
      "{\"ok\":false,\"error\":\"Unauthorized\"}"
    );
    return;
  }

  digitalWrite(LED1, LOW);
  digitalWrite(LED2, LOW);
  digitalWrite(LED3, LOW);

  Serial.println("All LEDs OFF");

  server.send(
    200,
    "application/json",
    "{\"ok\":true,\"message\":\"All LEDs OFF\"}"
  );
}

// ================= START SERVER =================

void startServer() {

  const char* headerKeys[] = {"X-ESP32-TOKEN"};
  server.collectHeaders(headerKeys, 1);

  server.on("/health", HTTP_GET, handleHealth);
  server.on("/relay", HTTP_POST, handleRelay);
  server.on("/all-off", HTTP_POST, handleAllOff);

  server.begin();

  serverStarted = true;

  Serial.println("HTTP Server Started!");
  Serial.println("Ready to receive commands.");
}

// ================= SETUP =================

void setup() {

  Serial.begin(115200);

  pinMode(LED1, OUTPUT);
  pinMode(LED2, OUTPUT);
  pinMode(LED3, OUTPUT);

  digitalWrite(LED1, LOW);
  digitalWrite(LED2, LOW);
  digitalWrite(LED3, LOW);

  Serial.println();
  Serial.println("==============================");
  Serial.println("SMART ASSISTANT ESP32");
  Serial.println("==============================");

  if (connectWiFi()) {
    startServer();
  }

  lastWifiAttempt = millis();
}

// ================= MAIN LOOP =================

void loop() {

  if (WiFi.status() == WL_CONNECTED) {

    if (!serverStarted) {
      startServer();
    }

    server.handleClient();

  } else {

    serverStarted = false;

    if (millis() - lastWifiAttempt >= 10000) {

      lastWifiAttempt = millis();

      Serial.println("WiFi disconnected. Reconnecting...");

      if (connectWiFi()) {
        startServer();
      }
    }
  }
}
