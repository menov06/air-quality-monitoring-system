#include <SoftwareSerial.h>
#include <DHT.h>

// ====================================================================
// --- PENGATURAN PIN ARDUINO UNO (Bisa diubah/disesuaikan nanti) ---
// ====================================================================
#define RX_PIN 2      // Hubungkan ke pin TX ESP8266 (D4)
#define TX_PIN 3      // Hubungkan ke pin RX ESP8266 (D3) via Pembagi Tegangan
#define DHTPIN 4      // Pin data untuk sensor DHT11
#define MQ135_PIN A0  // Pin analog untuk sensor MQ135
#define BUZZER_PIN 8  // Pin positif untuk Buzzer kecil

#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);
SoftwareSerial espSerial(RX_PIN, TX_PIN);

unsigned long waktuTerakhirKirim = 0;
const long jedaKirim = 10000; // Kirim tiap 10 detik (sinkron dengan ESP)

// Variabel status kendali alat (Default: Aktif/True)
bool deviceOn = true;
bool dhtOn = true;
bool mqOn = true;

void setup() {
  Serial.begin(9600);    // Debug ke Serial Monitor Laptop
  espSerial.begin(9600); // Komunikasi ke ESP8266
  dht.begin();
  
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW); // Pastikan buzzer mati di awal
  
  Serial.println("Arduino Uno Siap...");
}

void loop() {
  // ------------------------------------------------------------------
  // 1. MENERIMA PERINTAH KONTROL DARI WEB (DITERUSKAN OLEH ESP8266)
  // ------------------------------------------------------------------
  if (espSerial.available() > 0) {
    String payload = espSerial.readStringUntil('\n');
    payload.trim();
    Serial.println("Perintah Masuk: " + payload);
    
    // Perbaikan: Mendukung format dengan spasi maupun tanpa spasi
    if (payload.indexOf("\"device\": true") != -1 || payload.indexOf("\"device\":true") != -1) {
      deviceOn = true;
    } else if (payload.indexOf("\"device\": false") != -1 || payload.indexOf("\"device\":false") != -1) {
      deviceOn = false;
      noTone(BUZZER_PIN); // Langsung matikan buzzer jika alat dimatikan
    }
    
    if (payload.indexOf("\"dht11\": true") != -1 || payload.indexOf("\"dht11\":true") != -1) {
      dhtOn = true;
    } else if (payload.indexOf("\"dht11\": false") != -1 || payload.indexOf("\"dht11\":false") != -1) {
      dhtOn = false;
    }

    if (payload.indexOf("\"mq135\": true") != -1 || payload.indexOf("\"mq135\":true") != -1) {
      mqOn = true;
    } else if (payload.indexOf("\"mq135\": false") != -1 || payload.indexOf("\"mq135\":false") != -1) {
      mqOn = false;
    }
  }

  // ------------------------------------------------------------------
  // 2. MEMBACA SENSOR DAN MENGIRIM DATA KE ESP8266
  // ------------------------------------------------------------------
  if (millis() - waktuTerakhirKirim > jedaKirim) {
    waktuTerakhirKirim = millis();
    
    float suhu = 0.0;
    float kelembapan = 0.0;
    int gasValue = 0;
    
    // Logika Kontrol: Hanya baca jika status perangkat utama (deviceOn) aktif
    if (deviceOn) {
      if (dhtOn) {
        suhu = dht.readTemperature();
        kelembapan = dht.readHumidity();
        
        // Proteksi jika sensor dht gagal dibaca fisik
        if (isnan(suhu) || isnan(kelembapan)) {
          suhu = 0.0;
          kelembapan = 0.0;
        }
      }
      
      if (mqOn) {
        gasValue = analogRead(MQ135_PIN);
        
        // Contoh implementasi kontrol otomatis Buzzer:
        // Jika kadar gas di atas 700 ppm (Bahaya), bunyikan buzzer
        if (gasValue > 700) {
          tone(BUZZER_PIN, 1000); // Bunyi frekuensi 1KHz
        } else {
          noTone(BUZZER_PIN);
        }
      } else {
        noTone(BUZZER_PIN); // Matikan buzzer jika sensor MQ135 dinonaktifkan
      }
      
    } else {
      // Jika status utama "Matikan Alat", kirim nilai 0 ke web
      suhu = 0.0;
      kelembapan = 0.0;
      gasValue = 0;
      noTone(BUZZER_PIN);
    }
    
    // Format string gabungan: "suhu,kelembapan,gas" (Sesuai kebutuhan parsing ESP8266)
    String dataKirim = String(suhu, 1) + "," + String(kelembapan, 1) + "," + String(gasValue);
    
    Serial.println("Mengirim ke ESP: " + dataKirim);
    espSerial.println(dataKirim); // Dilempar ke ESP8266
  }
}