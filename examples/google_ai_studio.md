# Google AI Studio / Gemini API - polaczenie z MCP

Google AI Studio (i samo Gemini API) potrafi wywolywac narzedzia MCP poprzez
**function calling**. Sa dwie sciezki:

## A) Najprostsza: Gemini CLI (lokalnie, stdio)

To zalecana droga na PC. Patrz `examples/gemini_settings.json` oraz sekcja
"Gemini CLI" w glownym README.

## B) Gemini API + MCP HTTP (programowo)

Od `google-genai` 1.x SDK potrafi przekazac sesje MCP bezposrednio do Gemini -
model sam wywola narzedzia. Wymaga to uruchomienia serwera w trybie HTTP:

```bash
python server.py --http
```

Przyklad uzycia (Python, klient laczacy Gemini z Twoim serwerem MCP):

```python
import asyncio
import os

from google import genai
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main() -> None:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    async with streamablehttp_client("http://127.0.0.1:8000/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            response = await client.aio.models.generate_content(
                model="gemini-2.5-flash",
                contents="Zapisz notatke 'zakupy' z trescia 'mleko, chleb' i potem ja przeczytaj.",
                config=genai.types.GenerateContentConfig(
                    temperature=0,
                    tools=[session],  # przekazujemy cala sesje MCP jako narzedzia
                ),
            )
            print(response.text)


asyncio.run(main())
```

## C) Google AI Studio (UI w przegladarce)

W Google AI Studio: **Build -> Tools -> Add MCP server**. Podaj publiczny URL
HTTPS swojego serwera (analogicznie jak w sekcji ChatGPT - przez ngrok lub
cloudflared). UI zaladuje liste narzedzi z `tools/list`.
