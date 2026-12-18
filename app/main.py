from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app import __version__
from app.checker import TemplateChecker
from app.models import CheckRequest, CheckResponse

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
templates = Jinja2Templates(directory=str(ROOT / "templates"))
checker = TemplateChecker.from_config_file()

app = FastAPI(
    title="Template Guard",
    description=(
        "Compliance checker for WhatsApp-style and email templates before "
        "Meta or ESP submission. Returns APPROVE, REVISE, or REJECT."
    ),
    version=__version__,
    contact={"name": "darhaiderimam", "url": "https://github.com/darhaiderimam/template-guard"},
    license_info={"name": "MIT"},
)

_static = REPO_ROOT / "static"
if _static.is_dir():
    app.mount("/static", StaticFiles(directory=str(_static)), name="static")


def _empty_form() -> dict[str, str]:
    return {
        "channel": "whatsapp",
        "category": "MARKETING",
        "subject": "",
        "header": "",
        "footer": "",
        "template": "",
    }


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home_get(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "home.html",
        {"form": _empty_form(), "result": None},
    )


@app.post("/", response_class=HTMLResponse, include_in_schema=False)
async def home_post(
    request: Request,
    channel: str = Form("whatsapp"),
    category: str = Form(""),
    subject: str = Form(""),
    header: str = Form(""),
    footer: str = Form(""),
    template: str = Form(""),
) -> HTMLResponse:
    form = {
        "channel": channel.strip().lower() or "whatsapp",
        "category": category.strip().upper(),
        "subject": subject,
        "header": header,
        "footer": footer,
        "template": template,
    }
    payload: dict[str, Any] = {
        "channel": form["channel"],
        "template": form["template"],
        "category": form["category"] or None,
        "subject": form["subject"] or None,
        "header": form["header"] or None,
        "footer": form["footer"] or None,
    }
    result = checker.check_payload(payload)
    return templates.TemplateResponse(
        request,
        "home.html",
        {"form": form, "result": result.to_dict()},
    )


@app.post("/api/check", response_model=CheckResponse, tags=["Checker"])
async def api_check(body: CheckRequest) -> JSONResponse:
    result = checker.check_payload(body.model_dump())
    return JSONResponse(content=result.to_dict())


@app.get("/health", tags=["Meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


# Validation errors for missing fields → 422 (FastAPI default)
@app.exception_handler(ValidationError)
async def validation_exception_handler(
    _request: Request, exc: ValidationError
) -> JSONResponse:
    return JSONResponse(status_code=422, content={"error": str(exc)})
