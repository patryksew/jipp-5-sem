/**
 * Arduino - Odbiornik danych z Micro:bita B (UART)
 * 
 * Połączenie fizyczne:
 *   Micro:bit TX (np. USB Serial lub Pin 0) -> Arduino RX (Pin 0 lub SoftwareSerial)
 *   Micro:bit GND                           -> Arduino GND (WSPÓLNA MASA!)
 */

#include <ArduinoJson.h>

// 1. Definicja struktury na dane wyniku gry
struct GameScore {
    char target_url[128];
    char player_id[64];
    int score;
};

// Globalna instancja struktury
GameScore currentScore;

void setup() {
    // Inicjalizacja portu szeregowego (taka sama prędkość jak w Micro:bicie: 115200)
    Serial.begin(115200);
    while (!Serial) {
        ; // Oczekiwanie na połączenie (dla płytek z wbudowanym USB, np. Leonardo/ESP32)
    }
    Serial.println("Arduino gotowe. Oczekiwanie na dane z Micro:bita...");
}

void loop() {
    // Sprawdzamy, czy w buforze UART są dostępne dane
    if (Serial.available() > 0) {
        // Odczytujemy całą linię JSON zakończoną znakiem nowej linii '\n'
        String jsonLine = Serial.readStringUntil('\n');
        jsonLine.trim(); // Usunięcie ewentualnych białych znaków i \r

        // Jeśli linia nie jest pusta, parsujemy JSON
        if (jsonLine.length() > 0) {
            Serial.println("\n--- ODEBRANO RAMKĘ UART ---");
            Serial.println(jsonLine);

            // Alokacja dokumentu JSON (StaticJsonDocument dla ArduinoJson v6 lub JsonDocument dla v7)
            StaticJsonDocument<256> doc;
            DeserializationError error = deserializeJson(doc, jsonLine);

            if (error) {
                Serial.print("Błąd parsowania JSON: ");
                Serial.println(error.c_str());
                return;
            }

            // 2. Wsadzenie danych do pól struktury GameScore
            strlcpy(currentScore.target_url, doc["target_url"] | "", sizeof(currentScore.target_url));
            strlcpy(currentScore.player_id, doc["player_id"] | "unknown", sizeof(currentScore.player_id));
            currentScore.score = doc["score"] | 0;

            // 3. Wypisanie zawartości struktury na Serial Monitor w celu weryfikacji
            Serial.println("\n[SUKCES] Dane poprawnie przepisane do struktury:");
            Serial.print("  currentScore.target_url = ");
            Serial.println(currentScore.target_url);
            Serial.print("  currentScore.player_id  = ");
            Serial.println(currentScore.player_id);
            Serial.print("  currentScore.score      = ");
            Serial.println(currentScore.score);
            Serial.println("--------------------------------------------");
        }
    }
}
