import pytest
from app.core.security import (
    hash_password, verify_password, validate_password_strength,
    create_access_token, create_refresh_token, decode_token,
    hash_token, encrypt_secret, decrypt_secret,
)


class TestPasswordHashing:
    def test_hash_and_verify(self):
        pwd = "SecurePass123!"
        hashed = hash_password(pwd)
        assert hashed != pwd
        assert verify_password(pwd, hashed)

    def test_wrong_password_fails(self):
        hashed = hash_password("CorrectPass123!")
        assert not verify_password("WrongPass123!", hashed)

    def test_hash_is_unique(self):
        pwd = "SamePassword123!"
        assert hash_password(pwd) != hash_password(pwd)  # Argon2 uses random salt


class TestPasswordValidation:
    def test_strong_password_passes(self):
        errors = validate_password_strength("StrongP@ss123")
        assert errors == []

    def test_too_short(self):
        errors = validate_password_strength("Ab1!")
        assert any("8 characters" in e for e in errors)

    def test_no_uppercase(self):
        errors = validate_password_strength("weakpass123!")
        assert any("uppercase" in e for e in errors)

    def test_no_digit(self):
        errors = validate_password_strength("NoDigitPass!")
        assert any("digit" in e for e in errors)

    def test_no_special_char(self):
        errors = validate_password_strength("NoSpecial123")
        assert any("special" in e for e in errors)


class TestJWT:
    def test_access_token_round_trip(self):
        user_id = "test-user-123"
        token = create_access_token(user_id)
        payload = decode_token(token)
        assert payload["sub"] == user_id
        assert payload["type"] == "access"

    def test_refresh_token_round_trip(self):
        user_id = "test-user-456"
        token = create_refresh_token(user_id)
        payload = decode_token(token)
        assert payload["sub"] == user_id
        assert payload["type"] == "refresh"
        assert "jti" in payload  # Ensure unique token ID

    def test_token_hash_is_deterministic(self):
        token = "some-refresh-token"
        assert hash_token(token) == hash_token(token)

    def test_different_tokens_different_hashes(self):
        assert hash_token("token1") != hash_token("token2")


class TestEncryption:
    def test_encrypt_decrypt_round_trip(self):
        secret = "super-secret-oauth-token"
        encrypted = encrypt_secret(secret)
        assert encrypted != secret
        assert decrypt_secret(encrypted) == secret

    def test_encrypt_produces_different_ciphertext(self):
        secret = "same-secret"
        assert encrypt_secret(secret) != encrypt_secret(secret)  # Fernet adds random IV
