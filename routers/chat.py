from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List
import os

from db import get_db
from models import QueryLog
from schemas import ChatIn, ChatOut
from groq_client import nl_to_sql

router = APIRouter(prefix="/chat", tags=["chat"])

APP_TOKEN = os.getenv("APP_TOKEN")  # optional simple auth


def _auth(x_token: Optional[str]):
    if APP_TOKEN and x_token != APP_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid token")


def _is_safe_sql(sql: str) -> bool:
    if not sql:
        return False
    s = sql.strip().lower()
    if ";" in s:
        return False
    if not s.startswith("select"):
        return False
    banned = ["insert", "update", "delete", "drop", "alter", "create", "grant", "revoke"]
    if any(b in s for b in banned):
        return False
    if " from customers" not in s:
        return False
    return True


@router.post("/", response_model=ChatOut)
def chat(
        payload: ChatIn,
        db: Session = Depends(get_db),
        x_token: Optional[str] = Header(default=None, convert_underscores=False),
):
    _auth(x_token)

    log = QueryLog(user_query=payload.query, generated_sql=None, error=None)
    db.add(log)
    db.commit()
    db.refresh(log)

    try:
        sql = nl_to_sql(payload.query)
        if not _is_safe_sql(sql):
            raise ValueError("Model produced unsafe or empty SQL.")
        log.generated_sql = sql
        db.add(log)
        db.commit()

        result = db.execute(text(sql))
        rows = [dict(r._mapping) for r in result]
        return ChatOut(sql=sql, rows=rows, error=None)

    except Exception as e:
        log.error = str(e)
        db.add(log)
        db.commit()
        raise HTTPException(status_code=400, detail=f"Failed to answer query: {e}")


# ──────────────────────────────────────────────
# 🧾 New Endpoint → Get Query Logs
# ──────────────────────────────────────────────
@router.get("/logs")
def get_query_logs(
        limit: int = 50,
        db: Session = Depends(get_db),
        x_token: Optional[str] = Header(default=None, convert_underscores=False),
):
    """
    Retrieve the latest query logs.
    - limit: number of logs to return (default: 50)
    """
    _auth(x_token)
    logs = (
        db.query(QueryLog)
        .order_by(QueryLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": log.id,
            "user_query": log.user_query,
            "generated_sql": log.generated_sql,
            "error": log.error,
            "created_at": log.created_at,
        }
        for log in logs
    ]
