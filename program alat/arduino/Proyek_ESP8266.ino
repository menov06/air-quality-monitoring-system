#include <SoftwareSerial.h>
#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <WiFiClient.h>

// --- PENGATURAN PIN SERIAL & WI-FI ---
#define RX_PIN D3
#define TX_PIN D4
SoftwareSerial unoSerial(RX_PIN, TX_PIN); 

const char* ssid = "LAPTOP-MM7TJJS8 9479";
const char* password = "6q16|9V9";

// --- PENGATURAN FLASK SERVER ---
// ALAMAT SUDAH DIPERBAIKI MENJADI /api/sensor
const char* flaskServer = "http://10.231.122.6:5000/api/sensor"; 

unsigned long waktuTerakhirKirim = 0;
const long jedaKirim = 10000; // Kirim tiap 10 detik

void setup() {
  Serial.begin(9600);
  unoSerial.begin(9600);
  
  WiFi.begin(ssid, password);
  Serial.print("Menyambung ke WiFi");
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println("\nWiFi Terhubung! IP ESP: " + WiFi.localIP().toString());
}

void loop() {
  if (unoSerial.available() > 0) {
    String dataMasuk = unoSerial.readStringUntil('\n');
    dataMasuk.trim(); 
    
    int indexKoma1 = dataMasuk.indexOf(',');
    int indexKoma2 = dataMasuk.indexOf(',', indexKoma1 + 1);
      
    if (indexKoma1 > 0 && indexKoma2 > 0) {
      String strSuhu = dataMasuk.substring(0, indexKoma1);
      String strKelembaban = dataMasuk.substring(indexKoma1 + 1, indexKoma2);
      String strUdara = dataMasuk.substring(indexKoma2 + 1);
        
      if ((millis() - waktuTerakhirKirim) > jedaKirim) {
        if (WiFi.status() == WL_CONNECTED) {
          WiFiClient client;
          HTTPClient http;
            
          http.begin(client, flaskServer);
          http.addHeader("Content-Type", "application/json"); 
            
          // FORMAT JSON SUDAH DIPERBAIKI MENGGUNAKAN BAHASA INGGRIS
          String jsonData = "{\"temperature\":" + strSuhu + ", \"humidity\":" + strKelembaban + ", \"gas\":" + strUdara + "}";
            
          Serial.println("\nMengirim POST ke Flask: " + jsonData);
            
          int httpCode = http.POST(jsonData); 
            
          if (httpCode > 0) {
            Serial.println("Sukses! Kode HTTP: " + String(httpCode));
          } else {
            Serial.println("Gagal terhubung! Error: " + http.errorToString(httpCode));
          }
          http.end(); 

          HTTPClient httpGet;
          // Ganti IP sesuai alamat server Flask kamu
          httpGet.begin(client, "http://10.231.122.6:5000/api/device");
          int getCode = httpGet.GET();
          
          if (getCode > 0) {
            String payload = httpGet.getString();
            Serial.println("Status Kontrol: " + payload);
            
            // Kirim string JSON payload ini ke Arduino Uno via Serial
            // Nanti Arduino Uno yang akan mematikan/menyalakan relay atau sensor
            unoSerial.println(payload); 
          }
          httpGet.end();
        }
        waktuTerakhirKirim = millis();
      }
    }
  }
}