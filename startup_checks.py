# startup_checks.py
import os
import time
import logging
from typing import Dict, Any

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text
from db import engine, Base, SessionLocal, ping_db
from seed import seed_customers

log = logging.getLogger("startup")

STARTUP_REPORT: Dict[str, Any] = {
    "db_ping_ok": False,
    "tables_created": False,
    "seeded": False,
    "groq_ok": None,
    "errors": [],
}


def _retry(func, tries=5, delay=0.8, what="operation"):
    last_err = None
    for i in range(1, tries + 1):
        try:
            return func()
        except Exception as e:
            last_err = e
            time.sleep(delay)
    raise last_err


def _check_groq() -> bool:
    # Soft check: we only verify env present, no external call required.
    key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    if not key or not key.strip():
        return False
    # Basic shape check (don’t call the API here to keep startup snappy)
    return len(key.strip()) > 10 and isinstance(model, str) and len(model) > 0


def run_startup_checks() -> Dict[str, Any]:
    # 1) DB ping with retry
    try:
        _retry(ping_db, tries=5, delay=0.8, what="db ping")
        STARTUP_REPORT["db_ping_ok"] = True
        log.info("✅ Database connection OK.")
    except SQLAlchemyError as e:
        STARTUP_REPORT["errors"].append(f"DB ping failed: {e}")
        log.error(f"❌ Database connection FAILED: {e}")
        raise

    # 2) Create tables
    try:
        Base.metadata.create_all(bind=engine)
        STARTUP_REPORT["tables_created"] = True
        log.info("🧱 Tables ready.")
    except Exception as e:
        STARTUP_REPORT["errors"].append(f"Create tables failed: {e}")
        log.error(f"❌ Create tables failed: {e}")
        raise

    # 3) Optional seed on start (default true). Idempotent.
    seed_on_start = os.getenv("SEED_ON_START", "true").lower() in ("1", "true", "yes")
    if seed_on_start:
        try:
            db = SessionLocal()
            # Only seed if empty
            cnt = db.execute(text("SELECT COUNT(*) FROM customers")).scalar()
            if not cnt or int(cnt) == 0:
                seed_customers(db)
                STARTUP_REPORT["seeded"] = True
                log.info("🌱 Customers seeded (table was empty).")
            else:
                log.info(f"🌱 Seed skipped (customers already has {cnt} rows).")
        except Exception as e:
            STARTUP_REPORT["errors"].append(f"Seeding failed: {e}")
            log.warning(f"⚠️ Seeding failed: {e}")
        finally:
            try:
                db.close()
            except Exception:
                pass

    # 4) Soft Groq check (env only)
    try:
        groq_ok = _check_groq()
        STARTUP_REPORT["groq_ok"] = groq_ok
        if groq_ok:
            log.info("🧠 Groq config looks OK (env present).")
        else:
            log.warning("🧠 Groq config missing or invalid; set GROQ_API_KEY & GROQ_MODEL.")
    except Exception as e:
        STARTUP_REPORT["groq_ok"] = False
        STARTUP_REPORT["errors"].append(f"Groq check failed: {e}")
        log.warning(f"⚠️ Groq check failed: {e}")

    return STARTUP_REPORT
