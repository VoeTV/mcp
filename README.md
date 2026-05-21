# Przykładowy serwer MCP — ChatGPT, Claude, Gemini, Google AI Studio

Ten projekt to **gotowy szablon serwera MCP (Model Context Protocol)** napisany
w Pythonie. Jeden plik `server.py` obsługuje:

- **stdio** — dla klientów lokalnych (Claude Desktop, Gemini CLI, Cursor, VS Code…),
- **HTTP (Streamable HTTP)** — dla klientów zdalnych (ChatGPT Custom Connector,
  Google AI Studio).

## Czym jest MCP?

MCP (Model Context Protocol) to otwarty protokół, w którym **klient** (ChatGPT,
Claude, Gemini itp.) łączy się z **serwerem MCP**, a serwer wystawia mu:

- `tools` — funkcje, które model może wywoływać (np. `add`, `write_note`),
- `resources` — dane do odczytu (np. plik, rekord z bazy),
- `prompts` — szablony promptów.

Serwer może działać:

- przez **stdio** — host uruchamia go lokalnie jako proces (najczęstszy wariant
  dla aplikacji desktopowych),
- przez **HTTP/SSE** — host łączy się przez sieć (wymagane dla ChatGPT Cloud
  i Google AI Studio).

---

## 1. Wymagania

- **Python 3.10+** (zalecane 3.11 lub 3.12),
- `pip`,
- jeden z klientów: Claude Desktop, ChatGPT (Plus/Pro/Business/Enterprise),
  Gemini CLI, Google AI Studio.

Sprawdzenie:

```bash
python --version
```

---

## 2. Instalacja

```bash
# 1) Sklonuj repo
git clone https://github.com/VoeTV/mcp.git
cd mcp

# 2) Stwórz wirtualne środowisko
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3) Zainstaluj zależności
pip install -r requirements.txt
```

---

## 3. Uruchomienie

### Tryb stdio (dla Claude Desktop, Gemini CLI, Cursor, VS Code)

```bash
python server.py
```

Proces nasłuchuje na stdin/stdout i czeka aż host MCP się z nim połączy. Sam
go nie uruchamiasz „ręcznie” — to klient (np. Claude Desktop) wystartuje go
za Ciebie zgodnie z konfiguracją.

### Tryb HTTP (dla ChatGPT, Google AI Studio, klientów zdalnych)

```bash
python server.py --http --host 0.0.0.0 --port 8000
```

Serwer dostępny pod `http://127.0.0.1:8000/mcp`.

Test sanity-check (czy w ogóle odpowiada):

```bash
curl -X POST http://127.0.0.1:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

---

## 4. Co serwer udostępnia

Plik `server.py` definiuje:

| Narzędzie     | Opis                                                                |
|---------------|---------------------------------------------------------------------|
| `add`         | Dodawanie dwóch liczb                                               |
| `multiply`    | Mnożenie dwóch liczb                                                |
| `get_time`    | Bieżący czas w wybranej strefie (np. `Europe/Warsaw`)               |
| `list_notes`  | Lista zapisanych notatek                                            |
| `read_note`   | Odczyt notatki                                                      |
| `write_note`  | Zapis / nadpisanie notatki                                          |
| `delete_note` | Usunięcie notatki                                                   |
| `search`      | Wyszukiwanie po notatkach (format zgodny z ChatGPT Deep Research)   |
| `fetch`       | Pobranie zawartości notatki lub URL (format zgodny z Deep Research) |

Plus zasób `config://server` z metadanymi serwera.

Notatki trafiają domyślnie do `./notes/` — można zmienić zmienną środowiskową
`NOTES_DIR`.

---

## 5. Podpięcie do Claude Desktop (Windows / macOS / Linux)

1. Otwórz Claude Desktop.
2. **Settings → Developer → Edit Config** — otworzy się
   `claude_desktop_config.json`.
3. Wklej (i podmień ścieżkę na swoją absolutną):

   ```json
   {
     "mcpServers": {
       "example": {
         "command": "python",
         "args": ["C:\\sciezka\\do\\mcp\\server.py"],
         "env": {
           "NOTES_DIR": "C:\\sciezka\\do\\mcp\\notes"
         }
       }
     }
   }
   ```

   Plik konfiguracyjny:
   - **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
   - **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - **Linux**: `~/.config/Claude/claude_desktop_config.json`

4. **Zrestartuj Claude Desktop**. W oknie czatu pojawi się ikona narzędzi —
   powinieneś tam zobaczyć `example`.
5. Wpisz: *„Zapisz notatkę 'todo' z treścią 'kupić chleb' i potem ją przeczytaj.”*

> Jeśli używasz `venv`, w `command` podaj pełną ścieżkę do `python.exe` w środowisku,
> np. `C:\\sciezka\\do\\mcp\\.venv\\Scripts\\python.exe`. Inaczej Claude weźmie
> systemowego Pythona, który może nie mieć zainstalowanego `fastmcp`.

---

## 6. Podpięcie do Gemini CLI

```bash
# instalacja (jednorazowo)
npm install -g @google/gemini-cli

# logowanie
gemini auth
```

Edytuj `~/.gemini/settings.json` (Windows: `%USERPROFILE%\.gemini\settings.json`):

```json
{
  "mcpServers": {
    "example": {
      "command": "python",
      "args": ["/sciezka/do/mcp/server.py"],
      "env": {
        "NOTES_DIR": "/sciezka/do/mcp/notes"
      },
      "timeout": 30000,
      "trust": false
    }
  }
}
```

Sprawdź:

```bash
gemini
> /mcp
```

Powinieneś zobaczyć `example` z listą narzędzi.

---

## 7. Podpięcie do ChatGPT (Custom Connector)

ChatGPT łączy się **tylko po HTTPS**, więc na PC potrzebujesz tunelu
(ngrok / cloudflared).

1. Uruchom serwer:

   ```bash
   python server.py --http --host 0.0.0.0 --port 8000
   ```

2. Wystaw publiczny URL:

   ```bash
   ngrok http 8000
   # albo
   cloudflared tunnel --url http://localhost:8000
   ```

3. W ChatGPT: **Settings → Connectors → Advanced → Developer Mode (ON)**
   → **Create custom connector**.

4. Wpisz URL: `https://twoj-tunnel.ngrok-free.app/mcp`, autoryzacja `None`,
   zatwierdź.

5. W oknie czatu wybierz `Tools → example` i działaj.

> Tryb **Deep Research** wymaga narzędzi `search` i `fetch` — są zaimplementowane
> w `server.py` i operują na lokalnych notatkach + dowolnych adresach URL.

Szczegóły: [`examples/chatgpt_connector.md`](examples/chatgpt_connector.md).

---

## 8. Podpięcie do Google AI Studio / Gemini API

Trzy ścieżki — najprostsza to Gemini CLI (sekcja 6). Programowe podpięcie
przez Gemini API z `google-genai` SDK oraz dodanie serwera w UI Google AI
Studio (przez tunel HTTPS) opisałem w
[`examples/google_ai_studio.md`](examples/google_ai_studio.md).

---

## 9. Rozwiązywanie problemów

| Objaw                                            | Najczęstsza przyczyna                                                                 |
|--------------------------------------------------|---------------------------------------------------------------------------------------|
| Klient widzi serwer, ale „0 tools”               | Serwer wystartował innym Pythonem, bez `fastmcp`. Podaj absolutną ścieżkę do `python` z `venv`. |
| `spawn python ENOENT` (Claude/Gemini)            | Brak `python` w PATH klienta — wpisz pełną ścieżkę w `command`.                       |
| ChatGPT „failed to connect”                      | URL bez `https://`, brak `/mcp` na końcu, albo tunel nie żyje.                        |
| Działa w stdio, nie działa w HTTP (lub odwrotnie)| Stdio i HTTP to różne tryby — uruchom serwer z `--http`, jeśli klient łączy się przez sieć. |
| Notatki znikają                                  | `NOTES_DIR` ustawiony na ścieżkę względną, którą klient interpretuje inaczej. Zawsze podawaj absolutną. |
| Crash z `FileNotFoundError: SSL_CERT_FILE`       | Środowisko offline / firmowe proxy. Ustaw `FASTMCP_CHECK_FOR_UPDATES=off`, żeby wyłączyć check wersji. |

Diagnostyka: dodaj `--log-level=DEBUG` do `python server.py` i sprawdź wyjście
w logach klienta (Claude: `View → Toggle Developer Tools` → Console).

---

## 10. Co dalej

- Dodaj własne narzędzie: po prostu napisz funkcję i udekoruj ją `@mcp.tool`
  — FastMCP wygeneruje schemat z type hintów i docstringa.
- Dodaj OAuth / klucze API, gdy wystawiasz HTTP poza localhost.
- Spakuj jako Docker image — Cloud Run / Render / Fly.io poradzą sobie
  bez problemu (port `8000`, ścieżka `/mcp`).

Powodzenia.
