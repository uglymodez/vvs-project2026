import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    token: str
    database: str = "data/gymbot.sqlite3"

    @classmethod
    def load(cls):
        load_dotenv()
        token = os.getenv("BOT_TOKEN", "").strip()
        database = os.getenv("DATABASE_PATH", "data/gymbot.sqlite3")
        return cls(token, database)

