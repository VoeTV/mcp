"""
Przykładowy serwer MCP (Model Context Protocol).

Obsługuje dwa tryby uruchomienia:
  - stdio  -> dla klientów lokalnych (Claude Desktop, Gemini CLI, Cursor, VS Code, ...)
  - http   -> dla klientów zdalnych (ChatGPT Custom Connector, Google AI Studio, ...)

Uruchomienie:
  python server.py                   # tryb stdio (domyslny)
  python server.py --http            # tryb HTTP na 127.0.0.1:8000/mcp
  python server.py --http --host 0.0.0.0 --port 8080
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import pathlib
import sys
import urllib.parse
import urllib.request

from fastmcp import FastMCP

# --------------------------------------------------------------------------- #
# Konfiguracja serwera                                                        #
# --------------------------------------------------------------------------- #

# Katalog na notatki (mozna nadpisac zmienna srodowiskowa NOTES_DIR)
NOTES_DIR = pathlib.Path(os.environ.get("NOTES_DIR", "./notes")).resolve()
NOTES_DIR.mkdir(parents=True, exist_ok=True)

mcp = FastMCP(
    name="example-mcp-server",
    instructions=(
        "Serwer demo MCP. Udostepnia kilka prostych narzedzi: kalkulator, "
        "zegar, prosty system notatek oraz wyszukiwarke/fetcher tresci z sieci."
    ),
)

# --------------------------------------------------------------------------- #
# Narzedzia (tools)                                                           #
# --------------------------------------------------------------------------- #


@mcp.tool
def add(a: float, b: float) -> float:
    """Dodaje dwie liczby i zwraca wynik."""
    return a + b


@mcp.tool
def multiply(a: float, b: float) -> float:
    """Mnozy dwie liczby i zwraca wynik."""
    return a * b


@mcp.tool
def get_time(timezone: str = "UTC") -> str:
    """
    Zwraca aktualny czas w formacie ISO 8601.

    Args:
        timezone: Nazwa strefy czasowej (np. "UTC", "Europe/Warsaw").
                  Domyslnie UTC. Jezeli strefa jest nieznana, zwraca UTC.
    """
    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(timezone)
    except Exception:
        tz = _dt.timezone.utc
        timezone = "UTC"
    now = _dt.datetime.now(tz)
    return f"{now.isoformat()} ({timezone})"


@mcp.tool
def list_notes() -> list[str]:
    """Zwraca liste nazw zapisanych notatek."""
    return sorted(p.stem for p in NOTES_DIR.glob("*.md"))


@mcp.tool
def read_note(name: str) -> str:
    """
    Odczytuje notatke o podanej nazwie.

    Args:
        name: Nazwa notatki (bez rozszerzenia .md).
    """
    safe = pathlib.Path(name).name  # zapobiegamy ../ itp.
    path = NOTES_DIR / f"{safe}.md"
    if not path.exists():
        raise FileNotFoundError(f"Notatka '{safe}' nie istnieje.")
    return path.read_text(encoding="utf-8")


@mcp.tool
def write_note(name: str, content: str) -> str:
    """
    Zapisuje notatke. Nadpisuje, jezeli istnieje.

    Args:
        name: Nazwa notatki (bez rozszerzenia .md).
        content: Tresc notatki (Markdown).
    """
    safe = pathlib.Path(name).name
    path = NOTES_DIR / f"{safe}.md"
    path.write_text(content, encoding="utf-8")
    return f"Zapisano notatke: {path}"


@mcp.tool
def delete_note(name: str) -> str:
    """Usuwa notatke o podanej nazwie."""
    safe = pathlib.Path(name).name
    path = NOTES_DIR / f"{safe}.md"
    if path.exists():
        path.unlink()
        return f"Usunieto: {safe}"
    return f"Notatka '{safe}' nie istnieje."


# --------------------------------------------------------------------------- #
# Narzedzia search/fetch (zgodne z trybem Deep Research w ChatGPT)            #
# --------------------------------------------------------------------------- #


@mcp.tool
def search(query: str) -> dict:
    """
    Proste wyszukiwanie w notatkach po slowie kluczowym (case-insensitive).
    Zwraca format zgodny z ChatGPT Deep Research: {"results": [{id, title, url}]}.

    Args:
        query: Tekst do wyszukania w nazwach i tresci notatek.
    """
    q = query.lower().strip()
    results: list[dict] = []
    for path in sorted(NOTES_DIR.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            continue
        if q in path.stem.lower() or q in text.lower():
            results.append(
                {
                    "id": path.stem,
                    "title": path.stem,
                    "url": path.as_uri(),
                }
            )
    return {"results": results}


@mcp.tool
def fetch(id: str) -> dict:
    """
    Pobiera pelna tresc dokumentu po ID (zgodne z ChatGPT Deep Research).
    Tutaj ID = nazwa notatki LUB pelny URL http(s).

    Args:
        id: Identyfikator dokumentu (nazwa notatki) lub URL.
    """
    if id.startswith(("http://", "https://")):
        with urllib.request.urlopen(id, timeout=15) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        return {
            "id": id,
            "title": id,
            "text": text[:50_000],
            "url": id,
            "metadata": {"source": "http"},
        }

    safe = pathlib.Path(id).name
    path = NOTES_DIR / f"{safe}.md"
    if not path.exists():
        raise FileNotFoundError(f"Nie znaleziono dokumentu: {id}")
    return {
        "id": safe,
        "title": safe,
        "text": path.read_text(encoding="utf-8"),
        "url": path.as_uri(),
        "metadata": {"source": "local-note"},
    }


# --------------------------------------------------------------------------- #
# Zasoby (resources)                                                          #
# --------------------------------------------------------------------------- #


@mcp.resource("config://server")
def server_config() -> str:
    """Statyczna informacja o serwerze."""
    return json.dumps(
        {
            "name": "example-mcp-server",
            "notes_dir": str(NOTES_DIR),
            "version": "0.1.0",
        },
        indent=2,
        ensure_ascii=False,
    )


# --------------------------------------------------------------------------- #
# Entrypoint                                                                  #
# --------------------------------------------------------------------------- #


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Przykladowy serwer MCP.")
    parser.add_argument(
        "--http",
        action="store_true",
        help="Uruchom w trybie HTTP (Streamable HTTP) zamiast stdio.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host dla trybu HTTP.")
    parser.add_argument(
        "--port", type=int, default=8000, help="Port dla trybu HTTP (domyslnie 8000)."
    )
    parser.add_argument(
        "--path",
        default="/mcp",
        help="Sciezka HTTP, pod ktora dostepny jest serwer (domyslnie /mcp).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    if args.http:
        # Streamable HTTP - wspierane przez ChatGPT, Google AI Studio, Claude
        # (zdalnie) oraz wszystkie nowoczesne hosty MCP.
        mcp.run(
            transport="http",
            host=args.host,
            port=args.port,
            path=args.path,
        )
    else:
        # stdio - klasyczny tryb dla Claude Desktop, Gemini CLI, Cursor itd.
        mcp.run()


if __name__ == "__main__":
    main()
