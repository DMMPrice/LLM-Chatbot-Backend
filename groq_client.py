import os, json, re
import requests
from typing import Optional

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = """
You are a SQL query composer. Convert the user's natural-language question into a single ANSI SQL SELECT
query for the table 'customers' with columns: customer_id, name, gender, location.

Rules:
- Only output JSON: {"sql": "..."} — no code fences, no commentary.
- Only SELECT queries allowed. No INSERT/UPDATE/DELETE/DDL.
- Table name exactly: customers. Allowed columns: customer_id, name, gender, location.
- Use case-insensitive filters for gender/location when appropriate (LOWER(...)).
- If unsure, return a safe SELECT that returns all rows with a LIMIT 50.
- No semicolons.
Examples:
User: "Show me all female customers from Mumbai"
Return: {"sql": "SELECT customer_id, name, gender, location FROM customers WHERE LOWER(gender) = 'female' AND LOWER(location) = 'mumbai'"}
""".strip()


def _extract_json(text: str) -> Optional[dict]:
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r"{[\s\S]*}\s*$", text.strip())
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            return None
    return None


def nl_to_sql(user_query: str) -> str:
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": GROQ_MODEL,
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_query}
        ]
    }
    resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    data = _extract_json(content) or {}
    sql = data.get("sql", "").strip()
    return sql
