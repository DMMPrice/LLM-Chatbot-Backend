# main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from db import engine, Base, ping_db
from routers import chat
from startup_checks import run_startup_checks, STARTUP_REPORT
import logging

app = FastAPI(title="LLM Chatbot Backend", version="1.0.0")

# ──────────────────────────────────────────────
# Enable CORS (for frontend access)
# ──────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Replace with your frontend URL in production, e.g. ["http://localhost:5173"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ──────────────────────────────────────────────

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("startup")


@app.on_event("startup")
def on_startup():
    try:
        run_startup_checks()
    except SQLAlchemyError as e:
        raise


# --- Health / readiness ---
@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/_live")
def liveness():
    # process is alive
    return {"live": True}


@app.get("/_ready")
def readiness():
    # Ready if DB ping passed & tables created
    ready = bool(STARTUP_REPORT.get("db_ping_ok") and STARTUP_REPORT.get("tables_created"))
    code = 200 if ready else 503
    payload = {
        "ready": ready,
        "db_ping_ok": STARTUP_REPORT.get("db_ping_ok"),
        "tables_created": STARTUP_REPORT.get("tables_created"),
        "seeded": STARTUP_REPORT.get("seeded"),
        "groq_ok": STARTUP_REPORT.get("groq_ok"),
        "errors": STARTUP_REPORT.get("errors"),
    }
    if not ready:
        raise HTTPException(status_code=code, detail=payload)
    return payload


# Optional: expose a human-readable startup report
@app.get("/__startup_report")
def startup_report():
    return STARTUP_REPORT


# Routes
app.include_router(chat.router)
