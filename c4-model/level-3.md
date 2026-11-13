# Architektura Systemu w Modelu C4

Dokumentacja architektoniczna projektu **System Gry Zręcznościowej IoT (Micro:bit + Arduino + Online Leaderboard)** opracowana zgodnie ze standardem C4 model.

---

## Poziom 3: Komponenty (Components) – Backend REST API

Poziom 3 przedstawia dekompozycję wybranego kontenera na logiczne komponenty programistyczne wraz z ich odpowiedzialnościami i powiązaniami.

Niniejszy diagram dekomponuje kontener aplikacyjny **Backend REST API (FastAPI)** jako prosty serwis CRUD bez nadmiarowych warstw abstrakcji (bez osobnych serwisów i repozytoriów).

---

### Diagram komponentów

```mermaid
flowchart TD
    classDef person fill:#08427b,stroke:#073b6f,color:#fff;
    classDef container fill:#1168bd,stroke:#0b4884,color:#fff;
    classDef component fill:#2b78c5,stroke:#17528c,color:#fff;
    classDef db fill:#1168bd,stroke:#0b4884,color:#fff;
    classDef external fill:#6c757d,stroke:#495057,color:#fff;

    PLAYER["Gracz<br/><b>[Osoba]</b><br/><br/>Przeglądarka internetowa gracza"]:::person
    BLACKBOX["Czarna Skrzynka<br/><b>[System Zewnętrzny: Micro:bit B + Arduino]</b>"]:::external
    SPA["Frontend WWW<br/><b>[Kontener: HTML5 / JS Fetch]</b>"]:::container
    DB[("Baza Danych<br/><b>[Kontener: PostgreSQL / Neon]</b><br/>Tabela scores")]:::db

    subgraph BACKEND [" Kontener: Backend REST API (FastAPI) "]
        STATIC_SRV["Static Files Handler<br/><b>[Komponent: FastAPI StaticFiles]</b><br/><br/>Serwuje statyczne pliki aplikacji WWW<br/>(index.html, app.js)"]:::component

        SCORES_EP["Scores Endpoint (POST)<br/><b>[Komponent: FastAPI Router / Pydantic]</b><br/><br/>Obsługuje POST /api/scores.<br/>Waliduje {id, wynik} i nadaje timestamp"]:::component

        LEADERBOARD_EP["Leaderboard Endpoint (GET)<br/><b>[Komponent: FastAPI Router]</b><br/><br/>Obsługuje GET /api/leaderboard.<br/>Pobiera i zwraca posortowany ranking"]:::component

        DB_CONN["Database Client<br/><b>[Komponent: SQLModel / PostgreSQL]</b><br/><br/>Definiuje model tabeli scores, zarządza<br/>sesją i wykonuje operacje CRUD"]:::component
    end

    %% Relacje wejściowe
    PLAYER -->|"1. Pobiera stronę WWW<br/>[HTTP GET /]"| STATIC_SRV
    BLACKBOX -->|"2. Przesyła wynik gry (id, wynik)<br/>[HTTP POST /api/scores]"| SCORES_EP
    SPA -->|"3. Odpytuje o ranking<br/>[HTTP GET /api/leaderboard]"| LEADERBOARD_EP

    %% Relacje wewnętrzne
    SCORES_EP -->|"Zapisuje wynik z timestampem"| DB_CONN
    LEADERBOARD_EP -->|"Pobiera posortowane wyniki"| DB_CONN

    %% Relacja wyjściowa do DB
    DB_CONN -->|"Wykonuje zapytania SQL<br/>[SQL / SSL / TCP 5432]"| DB

    style BACKEND fill:#1168bd0d,stroke:#1168bd,stroke-width:2px,stroke-dasharray: 4 4;

    subgraph LEGEND ["Legenda"]
        direction LR
        L_PERSON["Osoba (Aktor)"]:::person
        L_COMP["Komponent"]:::component
        L_CONT["Kontener"]:::container
        L_DB[("Baza Danych")]:::db
        L_EXT["System Zewnętrzny"]:::external
        L_BOUND["Granica Kontenera"]
    end
    style LEGEND fill:transparent,stroke:#888,stroke-width:1px;
    style L_BOUND fill:#1168bd0d,stroke:#1168bd,stroke-width:2px,stroke-dasharray: 4 4;
```

---

### Opis komponentów kontenera Backend REST API

#### 1. Warstwa HTTP (Endpointy i pliki statyczne)
* **Static Files Handler (`FastAPI StaticFiles`):**
  - **Odpowiedzialność:** Udostępnia pliki statyczne interfejsu użytkownika (`index.html`, `app.js`) w odpowiedzi na żądania przeglądarki pod główny adres URL `/`.
  - **Interakcja:** Bezpośrednio odpowiada na zapytania klienta przeglądarkowego.
* **Scores Endpoint (`POST /api/scores`):**
  - **Odpowiedzialność:** Waliduje przychodzący JSON za pomocą modelu **Pydantic** (`id: str`, `wynik: int`), nadaje bieżący znacznik czasu (`datetime`) po stronie backendu i zleca zapis do bazy danych.
  - **Interakcja:** Korzysta bezpośrednio z `Database Client` i zwraca odpowiedź `201 Created`.
* **Leaderboard Endpoint (`GET /api/leaderboard`):**
  - **Odpowiedzialność:** Obsługuje opcjonalny parametr `limit` (np. domyślnie 10), pobiera posortowane malejąco wyniki, nadaje pozycje (`rank`) i zwraca listę rankingową w formacie JSON (`rank`, `player_id`, `score`, `timestamp`).
  - **Interakcja:** Korzysta bezpośrednio z `Database Client`.

#### 2. Dostęp do Danych (Prosty CRUD)
* **Database Client (`db.py` / `models.py` – SQLModel):**
  - **Odpowiedzialność:**
    - Zarządzanie silnikiem (`create_engine` / `create_async_engine`) i sesjami **SQLModel** łączącymi się z bazą danych PostgreSQL.
    - Definicja modelu `Score` (`table=True`) mapowanego na tabelę `scores` (`id`, `player_id`, `score`, `timestamp` jako `datetime`).
    - Realizacja operacji CRUD z wykorzystaniem SQLModel (`session.add(...)` dla `POST /api/scores` oraz `session.exec(select(Score).order_by(Score.score.desc()).limit(limit))` dla `GET /api/leaderboard`).
  - **Interakcja:** Łączy się przez sieć TCP (SSL, port 5432) z bazą danych PostgreSQL na platformie Neon.
