import os
from cryptography.fernet import Fernet, InvalidToken


class SecurityManager:
    def __init__(self, key: str) -> None:
        if not key:
            raise ValueError("APP_MASTER_KEY is missing. Add it to your .env file.")
        self._fernet = Fernet(key.encode("utf-8"))

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode("utf-8")).decode("utf-8")

    def decrypt(self, value: str) -> str:
        try:
            return self._fernet.decrypt(value.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Unable to decrypt value. Check APP_MASTER_KEY.") from exc


def load_master_key() -> str:
    key = os.getenv("APP_MASTER_KEY", "").strip()
    if not key:
        raise ValueError(
            "APP_MASTER_KEY is not set. Generate one and place it in .env before running."
        )
    return key
