"""Tests for CredentialEncryptor."""

import pytest
from cryptography.fernet import Fernet, InvalidToken

from context_lake.integrations.encryption import CredentialEncryptor


class TestCredentialEncryptor:
    """Tests for Fernet-based credential encryption."""

    def test_encrypt_decrypt_round_trip(self):
        """Test 1: encrypt() then decrypt() returns original dict."""
        key = Fernet.generate_key().decode()
        encryptor = CredentialEncryptor(key)
        original = {"api_key": "secret123", "url": "https://git.example.com"}

        encrypted = encryptor.encrypt(original)
        decrypted = encryptor.decrypt(encrypted)

        assert decrypted == original

    def test_decrypt_with_wrong_key_raises(self):
        """Test 2: decrypt() with wrong key raises InvalidToken."""
        key1 = Fernet.generate_key().decode()
        key2 = Fernet.generate_key().decode()
        encryptor1 = CredentialEncryptor(key1)
        encryptor2 = CredentialEncryptor(key2)

        encrypted = encryptor1.encrypt({"secret": "value"})

        with pytest.raises(InvalidToken):
            encryptor2.decrypt(encrypted)

    def test_generate_key_produces_valid_fernet_key(self):
        """Test 3: generate_key() returns a string decodable by Fernet."""
        key = CredentialEncryptor.generate_key()
        assert isinstance(key, str)
        # Should not raise -- valid Fernet key
        Fernet(key.encode())
