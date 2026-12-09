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
        if not token or token == "put_your_botfather_token_here":
            raise ValueError("Добавь BOT_TOKEN в .env (токен выдаёт @BotFather).")
        return cls(token, os.getenv("DATABASE_PATH", "data/gymbot.sqlite3"))
