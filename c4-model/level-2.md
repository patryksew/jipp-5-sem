# Architektura Systemu w Modelu C4

Dokumentacja architektoniczna projektu **System Gry Zręcznościowej IoT (Micro:bit + Arduino + Online Leaderboard)** opracowana zgodnie ze standardem C4 model.

---

## Poziom 2: Kontenery (Containers)

Diagram kontenerów przedstawia architekturę techniczną wysokiego poziomu – dekompozycję **Systemu Gry Zręcznościowej IoT** na niezależnie wdrażalne jednostki wykonawcze (aplikacje, bazy danych, firmware) oraz protokoły komunikacji między nimi.

W naszym systemie zdefiniowano następujące kontenery:
1. **Konsola Gry (Micro:bit A)** – aplikacja wbudowana (firmware MicroPython).
2. **Frontend WWW** – strona internetowa z wynikami w przeglądarce.
3. **Backend REST API** – FastAPI + SQLModel na Vercel.
4. **Baza Danych** – PostgreSQL na platformie Neon.

Pomiędzy konsolą a backendem pośredniczy **Czarna Skrzynka** (Micro:bit B + Arduino).

### Diagram kontenerów

```mermaid
flowchart TD
    classDef person fill:#08427b,stroke:#073b6f,color:#fff;
    classDef container fill:#1168bd,stroke:#0b4884,color:#fff;
    classDef db fill:#1168bd,stroke:#0b4884,color:#fff;
    classDef external fill:#6c757d,stroke:#495057,color:#fff;

    PLAYER["Gracz<br/><b>[Osoba]</b><br/><br/>Gra na fizycznej konsoli oraz<br/>przegląda ranking wyników w przeglądarce"]:::person

    BLACKBOX["Czarna Skrzynka<br/><b>[System Zewnętrzny]</b><br/><br/>Bramka Wi-Fi (Micro:bit B + Arduino).<br/>Odbiera pakiet radiowy i wysyła HTTP POST"]:::external

    subgraph SYS_IOT [" System: System Gry Zręcznościowej IoT "]
        MB_CONSOLE["Konsola Gry (Micro:bit A)<br/><b>[Kontener: Firmware MicroPython]</b><br/><br/>Realizuje logikę gry, obsługę przycisków,<br/>matrycy LED 5x5 oraz nadawanie radiowe"]:::container

        SPA["Frontend WWW<br/><b>[Kontener: HTML5 / JavaScript Fetch]</b><br/><br/>Pobiera i prezentuje tabelę rankingu"]:::container

        API["Backend REST API<br/><b>[Kontener: Python / FastAPI / SQLModel / Vercel]</b><br/><br/>Obsługuje endpointy REST API, przetwarza wyniki<br/>oraz serwuje pliki statyczne frontendu"]:::container

        DB[("Baza Danych<br/><b>[Kontener: PostgreSQL / Neon]</b><br/><br/>Trwały magazyn danych. Przechowuje wpisy<br/>rankingowe w tabeli scores")]:::db
    end

    %% Przepływ danych
    PLAYER -->|"1. Gra w grę zręcznościową<br/>[Przyciski fizyczne / LED]"| MB_CONSOLE
    MB_CONSOLE -->|"2. Wysyła player_id, score, target_url<br/>[Radio 2.4 GHz]"| BLACKBOX
    BLACKBOX -->|"3. POST /api/scores (id, wynik)<br/>[HTTP / JSON / Wi-Fi]"| API

    API -->|"4. Zapisuje i odczytuje wyniki<br/>[SQL / TCP 5432]"| DB

    PLAYER -->|"5. Pobiera stronę WWW<br/>[Przeglądarka / HTTP GET /]"| API
    PLAYER -->|"6. Przegląda ranking<br/>[Przeglądarka WWW]"| SPA
    SPA -->|"7. Pobiera dane rankingu<br/>[HTTP GET /api/leaderboard / JSON]"| API

    style SYS_IOT fill:#1168bd0d,stroke:#1168bd,stroke-width:2px,stroke-dasharray: 4 4;

    subgraph LEGEND ["Legenda"]
        direction LR
        L_PERSON["Osoba (Aktor)"]:::person
        L_CONT["Kontener"]:::container
        L_DB[("Baza Danych")]:::db
        L_EXT["System Zewnętrzny"]:::external
        L_BOUND["Granica Systemu"]
    end
    style LEGEND fill:transparent,stroke:#888,stroke-width:1px;
    style L_BOUND fill:#1168bd0d,stroke:#1168bd,stroke-width:2px,stroke-dasharray: 4 4;
```

### Opis kontenerów

#### 1. Kontenery Systemu Gry Zręcznościowej IoT
* **Konsola Gry (Micro:bit A) [MicroPython]:**
  - **Odpowiedzialność:** Pętla gry zręcznościowej, detekcja wejść z przycisków i sensorów, wyświetlanie animacji i punktów na matrycy LED 5x5.
  - **Komunikacja:** Po zakończeniu rozgrywki nadaje bezprzewodowo pakiet radiowy (2.4 GHz) zawierający identyfikator gracza, wynik oraz `target_url`.
* **Frontend WWW (Fetch API):**
  - **Odpowiedzialność:** Lekki interfejs użytkownika uruchamiany w przeglądarce internetowej gracza.
  - **Komunikacja:** Wysyła żądania `GET /api/leaderboard` do Backend API i wstawia dane do tabeli rankingu.
* **Backend REST API [Python, FastAPI, SQLModel, Vercel]:**
  - **Odpowiedzialność:**
    - Udostępnienie endpointa `POST /api/scores` do zapisu nowego wyniku (`{id, wynik}`) nadesłanego przez bramkę sieciową, wraz z nadaniem aktualnego znacznika czasu (`timestamp`).
    - Udostępnienie endpointa `GET /api/leaderboard` zwracającego posortowany ranking wyników.
    - Serwowanie statycznych plików strony WWW (`index.html`, `app.js`).
  - **Komunikacja:** Odbiera ruch HTTP od Czarnej Skrzynki, przeglądarki gracza (pliki statyczne) oraz Frontendu; komunikuje się z bazą danych przez protokół PostgreSQL (SSL / TCP port 5432).
* **Baza Danych [PostgreSQL, Neon]:**
  - **Odpowiedzialność:** Trwałe przechowywanie historii wyników w pojedynczej tabeli `scores` (`id`, `player_id`, `score`, `timestamp` jako `TIMESTAMP / datetime`).
  - **Komunikacja:** Połączenie TCP na domyślnym porcie 5432 z kontenerem Backend API.

#### 2. Systemy zewnętrzne
* **Czarna Skrzynka [Micro:bit B + Arduino]:**
  - Zewnętrzny moduł transmisyjny: odbiera radiowy komunikat z Micro:bita A, formatuje go do JSON i przesyła jako żądanie HTTP `POST` pod wskazany `target_url` serwera.
