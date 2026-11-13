# Architektura Systemu w Modelu C4

Dokumentacja architektoniczna projektu **System Gry Zręcznościowej IoT (Micro:bit + Arduino + Online Leaderboard)** opracowana zgodnie ze standardem C4 model.

---

## Poziom 1: Kontekst Systemu (System Context)

Diagram kontekstu przedstawia **System Gry Zręcznościowej IoT** na najwyższym poziomie abstrakcji, jego granice, użytkowników (aktorów) oraz relacje z zewnętrznym systemem pośredniczącym w transmisji.

System obejmuje zarówno część wbudowaną (konsolę **Micro:bit A**), jak i serwerowo-webową (**Platformę Rankingu Online**), a w przesyle danych między nimi pośredniczy zewnętrzna **Czarna Skrzynka** (bramka Wi-Fi).

### Diagram kontekstu

```mermaid
flowchart TD
    classDef person fill:#08427b,stroke:#073b6f,color:#fff;
    classDef internal fill:#1168bd,stroke:#0b4884,color:#fff;
    classDef external fill:#6c757d,stroke:#495057,color:#fff;

    PLAYER["Gracz<br/><b>[Osoba]</b><br/><br/>Gra na fizycznej konsoli oraz<br/>przegląda ranking wyników w przeglądarce"]:::person

    SYSTEM["System Gry Zręcznościowej IoT<br/><b>[System]</b><br/><br/>Obsługuje rozgrywkę (Micro:bit A),<br/>odbiera i utrwala wyniki przez REST API<br/>oraz serwuje ranking WWW"]:::internal
    BLACKBOX["Czarna Skrzynka<br/><b>[System Zewnętrzny]</b><br/><br/>Bramka Wi-Fi (Micro:bit B + Arduino).<br/>Odbiera pakiet radiowy i wysyła HTTP POST"]:::external

    PLAYER -->|"1. Gra w grę zręcznościową<br/>[Przyciski / LED]"| SYSTEM
    SYSTEM -->|"2. Wysyła wynik i target_url<br/>[Radio 2.4 GHz]"| BLACKBOX
    BLACKBOX -->|"3. Przesyła wynik (id, wynik)<br/>[HTTP POST (JSON) / Wi-Fi]"| SYSTEM
    PLAYER -->|"4. Przegląda ranking wyników<br/>[Przeglądarka WWW / HTTP]"| SYSTEM

    subgraph LEGEND ["Legenda"]
        direction LR
        L_PERSON["Osoba (Aktor)"]:::person
        L_SYS["System (Nasz zakres)"]:::internal
        L_EXT["System Zewnętrzny"]:::external
    end
    style LEGEND fill:transparent,stroke:#888,stroke-width:1px;
```

### Opis elementów kontekstu

#### 1. Aktorzy (People)
* **Gracz (Player):**
  - Wchodzi w bezpośrednią, fizyczną interakcję z konsolą Micro:bit A (sterowanie przyciskami, obserwacja gry na matrycy LED).
  - Korzysta z przeglądarki internetowej, aby sprawdzać aktualne wyniki w rankingu.

#### 2. System główny (Our Software System)
* **System Gry Zręcznościowej IoT:**
  - Zintegrowany system obejmujący część wbudowaną oraz serwerowo-webową:
    - **Konsola Gry (Micro:bit A, firmware MicroPython):** odpowiada za pętlę gry, zliczanie punktów, a po zakończeniu rozgrywki za nadanie bezprzewodowego komunikatu radiowego zawierającego `player_id`, `score` oraz `target_url`.
    - **Platforma Rankingu Online (FastAPI + PostgreSQL + statyczny interfejs WWW):** wystawia punkt końcowy REST API do odbioru wyników, zapisuje je trwale w relacyjnej bazie danych oraz serwuje stronę WWW z tabelą wyników.

#### 3. Systemy zewnętrzne (External Systems)
* **Czarna Skrzynka (Bramka Wi-Fi: Micro:bit B + Arduino):**
  - Zewnętrzny węzeł transmisyjny pośredniczący w komunikacji.
  - Odbiera pakiet radiowy od konsoli i wykonuje żądanie sieciowe `POST` pod wskazany w pakiecie adres `target_url`.
