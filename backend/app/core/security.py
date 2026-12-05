import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerifyMismatchError):
        return False


def random_token(byte_count: int = 32) -> str:
    return secrets.token_urlsafe(byte_count)


def random_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def keyed_hash(value: str, secret: str) -> str:
    return hmac.new(secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def hashes_match(stored_hash: str, value: str, secret: str) -> bool:
    return hmac.compare_digest(stored_hash, keyed_hash(value, secret))
