# ChatGPT - Custom MCP Connector

ChatGPT podlacza sie do MCP **wylacznie przez HTTP** (nie stdio). Wymagane:

- plan **Plus / Pro / Business / Enterprise / Edu**,
- wlaczony **Developer Mode** w ustawieniach (Settings -> Connectors -> Advanced -> Developer Mode),
- publiczny adres URL Twojego serwera (HTTPS).

## 1. Uruchom serwer w trybie HTTP

```bash
python server.py --http --host 0.0.0.0 --port 8000
```

Serwer dostepny pod: `http://<TWOJ_HOST>:8000/mcp`

## 2. Wystaw na publiczny URL (HTTPS)

Najprostsza opcja - tunel ngrok lub cloudflared:

```bash
# ngrok
ngrok http 8000
# -> https://abcd-1234.ngrok-free.app  (tego URL uzyjesz nizej)

# albo cloudflared
cloudflared tunnel --url http://localhost:8000
```

## 3. Dodaj connector w ChatGPT

1. Otworz **Settings -> Connectors -> Create / Add custom connector**.
2. Pola:
   - **Name**: `example`
   - **MCP Server URL**: `https://abcd-1234.ngrok-free.app/mcp`
   - **Authentication**: `None` (do testow lokalnych) lub OAuth/Bearer dla produkcji.
3. Kliknij **Connect**, potwierdz uprawnienia.

## 4. Uzycie w czacie

W oknie ChatGPT wybierz **Tools -> example** i napisz np.:

> Wypisz moje notatki, a potem zapisz nowa notatke "todo" z trescia "kupic mleko".

Tryb **Deep Research** w ChatGPT wymaga aby serwer udostepnial narzedzia
`search` i `fetch` - oba sa juz zaimplementowane w `server.py`.
