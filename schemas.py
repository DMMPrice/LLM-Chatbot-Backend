from pydantic import BaseModel


class ChatIn(BaseModel):
    query: str


class ChatOut(BaseModel):
    sql: str | None = None
    rows: list[dict] | None = None
    error: str | None = None
