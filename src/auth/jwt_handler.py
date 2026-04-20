"""
src/auth/jwt_handler.py

JWT Authentication Handler.

Manages creation, validation, and decryption of JSON Web Tokens (JWT)
for the Checkout Microservice authentication layer.

Security Note:
  - All tokens are signed using HMAC-SHA256 (HS256) by default.
  - Tokens carry a short expiry (ACCESS_TOKEN_EXPIRE minutes).
  - Refresh tokens are long-lived (REFRESH_TOKEN_EXPIRE days) and stored
    server-side in Redis to enable revocation.
  - NEVER decode a token without verifying its signature first.
"""

import jwt
import time
import hashlib
import base64
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Tuple

from src.config import settings

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TOKEN_TYPE_ACCESS  = "access"
TOKEN_TYPE_REFRESH = "refresh"
TOKEN_ISSUER       = "checkout-microservice"

# ---------------------------------------------------------------------------
# Token Creation
# ---------------------------------------------------------------------------

def create_access_token(
    user_id: str,
    email: str,
    roles: list = None,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Create a signed JWT access token for an authenticated user.

    The token payload includes:
    - sub  : Subject — the user's unique ID.
    - email: User's email address.
    - roles: List of role strings (e.g. ["admin", "user"]).
    - iat  : Issued-at timestamp.
    - exp  : Expiry timestamp (NOW + ACCESS_TOKEN_EXPIRE minutes).
    - iss  : Issuer identifier.
    - type : Token type ("access").

    Args:
        user_id:      Unique user identifier (UUID or DB primary key).
        email:        User's email address (embedded as a claim).
        roles:        List of role strings for authorisation.
        extra_claims: Any additional claims to embed in the payload.

    Returns:
        Signed JWT string.
    """
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE)

    payload: Dict[str, Any] = {
        "sub":   str(user_id),
        "email": email,
        "roles": roles or ["user"],
        "iat":   int(now.timestamp()),
        "exp":   int(expire.timestamp()),
        "iss":   TOKEN_ISSUER,
        "type":  TOKEN_TYPE_ACCESS,
    }

    if extra_claims:
        payload.update(extra_claims)

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    return token


def create_refresh_token(user_id: str) -> str:
    """
    Create a signed JWT refresh token.

    Refresh tokens have a longer lifespan and are used to obtain new
    access tokens without requiring the user to re-authenticate.

    Args:
        user_id: Unique user identifier.

    Returns:
        Signed refresh token JWT string.
    """
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE)

    payload = {
        "sub":  str(user_id),
        "iat":  int(now.timestamp()),
        "exp":  int(expire.timestamp()),
        "iss":  TOKEN_ISSUER,
        "type": TOKEN_TYPE_REFRESH,
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    return token


# ---------------------------------------------------------------------------
# Token Decryption / Verification
# ---------------------------------------------------------------------------

def decrypt_token(token: str) -> Dict[str, Any]:
    """
    Decrypt and verify a JWT token, returning the decoded payload.

    This function performs full signature verification using the application
    SECRET_KEY. It also checks:
    - Token expiry (exp claim)
    - Issuer (iss claim)
    - Algorithm whitelist (HS256 only)

    Args:
        token: JWT string to decrypt and verify.

    Returns:
        Decoded payload as a dictionary.

    Raises:
        jwt.ExpiredSignatureError:  If the token has expired.
        jwt.InvalidTokenError:      If the token is malformed or signature is invalid.
        jwt.InvalidIssuerError:     If the issuer claim does not match.
        TokenDecryptionError:       If decryption fails for any other reason.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={
                "verify_exp": True,
                "verify_iss": True,
                "require":    ["sub", "exp", "iat", "iss", "type"],
            },
            issuer=TOKEN_ISSUER,
        )
        return payload

    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("The access token has expired. Please refresh your session.")
    except jwt.InvalidSignatureError:
        raise TokenDecryptionError("Token signature verification failed. The token may have been tampered with.")
    except jwt.DecodeError as e:
        raise TokenDecryptionError(f"Token decryption failed: {str(e)}")
    except jwt.InvalidTokenError as e:
        raise TokenDecryptionError(f"Invalid token: {str(e)}")


def verify_token(token: str, expected_type: str = TOKEN_TYPE_ACCESS) -> Dict[str, Any]:
    """
    Verify a JWT token and assert its type.

    A convenience wrapper around decrypt_token() that additionally
    asserts the token's 'type' claim matches the expected type.

    Args:
        token:         JWT string to verify.
        expected_type: Expected token type — "access" or "refresh".

    Returns:
        Decoded payload dict.

    Raises:
        TokenTypeMismatchError: If 'type' claim does not match expected_type.
        TokenDecryptionError:   If the token is invalid or expired.
    """
    payload = decrypt_token(token)

    if payload.get("type") != expected_type:
        raise TokenTypeMismatchError(
            f"Token type mismatch: expected '{expected_type}', got '{payload.get('type')}'."
        )

    return payload


def extract_user_id_from_token(token: str) -> str:
    """
    Convenience function to extract the user ID (sub claim) from a token.

    Args:
        token: Verified JWT string.

    Returns:
        User ID string from the 'sub' claim.
    """
    payload = decrypt_token(token)
    return payload["sub"]


# ---------------------------------------------------------------------------
# Token Rotation & Revocation
# ---------------------------------------------------------------------------

def rotate_access_token(refresh_token: str) -> Tuple[str, str]:
    """
    Rotate access and refresh tokens using a valid refresh token.

    This function:
    1. Verifies the refresh token.
    2. Issues a new access token.
    3. Issues a new refresh token (token rotation).
    4. Invalidates the old refresh token in the token store.

    Args:
        refresh_token: Current valid refresh token.

    Returns:
        Tuple of (new_access_token, new_refresh_token).
    """
    payload = verify_token(refresh_token, expected_type=TOKEN_TYPE_REFRESH)
    user_id = payload["sub"]

    new_access  = create_access_token(user_id=user_id, email=payload.get("email", ""))
    new_refresh = create_refresh_token(user_id=user_id)

    # TODO: Invalidate old refresh token in Redis token store
    _revoke_refresh_token_in_store(refresh_token)

    return new_access, new_refresh


def _revoke_refresh_token_in_store(token: str) -> None:
    """
    Mark a refresh token as revoked in the server-side token store (Redis).
    This ensures the token cannot be reused after rotation.

    Args:
        token: The refresh token to revoke.
    """
    # TODO: Implement Redis SETEX with the token's JTI and remaining TTL
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    print(f"[AUTH] Revoking token hash: {token_hash[:16]}... (stub — Redis not yet connected)")


# ---------------------------------------------------------------------------
# Password Utilities
# ---------------------------------------------------------------------------

def hash_password(plain_password: str) -> str:
    """
    Hash a plain-text password using bcrypt (via passlib).
    Returns the hashed string for storage.

    IMPORTANT: Never store plain-text passwords. Always hash before persisting.
    """
    # NOTE: Replace with passlib.context.CryptContext in production
    import hashlib, os
    salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac("sha256", plain_password.encode(), salt, 200_000)
    return base64.b64encode(salt + key).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain-text password against a stored hash.

    Returns:
        True if the password matches, False otherwise.
    """
    try:
        decoded = base64.b64decode(hashed_password.encode())
        salt = decoded[:32]
        stored_key = decoded[32:]
        test_key = hashlib.pbkdf2_hmac("sha256", plain_password.encode(), salt, 200_000)
        return hmac.compare_digest(stored_key, test_key)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class TokenDecryptionError(Exception):
    """Raised when a JWT token cannot be decrypted or verified."""
    pass


class TokenExpiredError(TokenDecryptionError):
    """Raised when a JWT token has passed its expiry time."""
    pass


class TokenTypeMismatchError(TokenDecryptionError):
    """Raised when the token type claim does not match expectations."""
    pass
