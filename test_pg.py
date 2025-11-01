import os
from urllib.parse import unquote
from dotenv import load_dotenv, find_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv(find_dotenv())

print("Loaded .env from:", find_dotenv())
PG_HOST = os.getenv("PG_HOST");      print("PG_HOST:", PG_HOST)
PG_PORT = os.getenv("PG_PORT");      print("PG_PORT:", PG_PORT)
PG_USER = os.getenv("PG_USER");      print("PG_USER:", PG_USER)
RAW = os.getenv("PG_PASSWORD");      print("PG_PASSWORD raw length:", len(RAW or 0))
PW  = unquote(RAW or "").strip();    print("PG_PASSWORD decoded length:", len(PW))
PG_DB = os.getenv("PG_DB");          print("PG_DB:", PG_DB)
DATABASE_URL = os.getenv("DATABASE_URL")
print("DATABASE_URL set?", bool(DATABASE_URL))

if not DATABASE_URL:
    DATABASE_URL = str(URL.create(
        "postgresql+psycopg", PG_USER, PW, PG_HOST, int(PG_PORT or 5432), PG_DB
    ))
print("Connecting to:", DATABASE_URL.replace(PW, "***"))

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
with engine.connect() as c:
    print("SELECT 1 =>", c.execute(text("SELECT 1")).scalar())
