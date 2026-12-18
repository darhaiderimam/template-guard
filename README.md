# Template Guard

[![CI](https://github.com/darhaiderimam/template-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/darhaiderimam/template-guard/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-black?logo=vercel&logoColor=white)](https://template-guard.vercel.app/)

WhatsApp and email **template compliance checker** — catch placeholder, spam, opt-out, URL, and length issues **before** you submit to Meta or your ESP.

**Verdicts:** `APPROVE` · `REVISE` · `REJECT`

## Live demo

**https://template-guard.vercel.app/**

![Template Guard screenshot](docs/screenshot.png)

## Features

| Check | What it catches |
| --- | --- |
| Placeholders | Unbalanced `{{…}}`, non-sequential `{{1}}/{{2}}`, mixed named/numeric |
| Spam risk | Forbidden phrases, ALL CAPS ratio, excessive `!` |
| Opt-out | Missing unsubscribe / STOP language on **MARKETING** |
| Category hint | UTILITY vs MARKETING heuristics (+ mismatch warnings) |
| URLs | Presence, count limits, shortened-link warnings |
| Length | WhatsApp header/body/footer-style limits; email subject length |

Rules live in [`config/rules.yaml`](config/rules.yaml) — tweak thresholds without touching code.

## Deploy on Vercel

Import this GitHub repo in Vercel. Framework: **FastAPI** (auto-detected from `app/main.py`). No build command needed.

## Quick start (Docker)

```bash
docker compose up --build -d
```

- UI: [http://localhost:8094](http://localhost:8094)
- API: `POST http://localhost:8094/api/check`
- OpenAPI: [http://localhost:8094/docs](http://localhost:8094/docs)

```bash
curl -s http://localhost:8094/api/check \
  -H 'Content-Type: application/json' \
  -d '{
    "channel": "whatsapp",
    "category": "UTILITY",
    "header": "Order update",
    "template": "Hi {{1}}, your order {{2}} has shipped.\nTrack: https://brand.example/track/{{2}}",
    "footer": "Need help? Reply to this message."
  }'
```

## Local (no Docker)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest
uvicorn app.main:app --reload --port 8094
```

## API

`POST /api/check`

```json
{
  "channel": "whatsapp",
  "category": "MARKETING",
  "template": "…",
  "subject": "optional for email",
  "header": "optional WA",
  "footer": "optional WA"
}
```

Response includes `verdict`, `findings[]`, `category_hint`, and `summary`.

Interactive schema: `/docs` (Swagger) or `/openapi.json`.

## Examples

| File | Expected tone |
| --- | --- |
| [`examples/whatsapp-good.txt`](examples/whatsapp-good.txt) | Clean utility |
| [`examples/whatsapp-bad.txt`](examples/whatsapp-bad.txt) | Spam + bad placeholders |
| [`examples/email-good.txt`](examples/email-good.txt) | Marketing + opt-out |
| [`examples/email-bad.txt`](examples/email-bad.txt) | Caps / short links / no opt-out |

## Tests

```bash
pytest
# or (no local Python):
docker run --rm -v "$PWD":/app -w /app python:3.12-slim \
  bash -c "pip install -r requirements.txt && pytest"
```

## Stack

- Python 3.11+ / FastAPI / uvicorn (port **8094**)
- pytest
- GitHub Actions CI
- Rules config: YAML

## License

[MIT](LICENSE) © darhaiderimam
