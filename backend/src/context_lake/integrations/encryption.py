"""Fernet-based credential encryption for integration configs."""

import json

from cryptography.fernet import Fernet


class CredentialEncryptor:
    """Encrypts and decrypts credential dictionaries using Fernet symmetric encryption."""

    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key.encode() if isinstance(key, str) else key)

    def encrypt(self, credentials: dict) -> str:
        """Encrypt a credentials dict to a Fernet token string."""
        plaintext = json.dumps(credentials).encode()
        return self._fernet.encrypt(plaintext).decode()

    def decrypt(self, token: str) -> dict:
        """Decrypt a Fernet token string back to a credentials dict."""
        plaintext = self._fernet.decrypt(token.encode())
        return json.loads(plaintext)

    @staticmethod
    def generate_key() -> str:
        """Generate a new Fernet key as a string."""
        return Fernet.generate_key().decode()
