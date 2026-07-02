# auth.py
import hashlib

def hash_password(password: str) -> str:
    """
    Hashes a plain text password using SHA-256 and returns a 64-character hexadecimal string.
    """
    if not password:
        return ""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def authenticate_user(db_conn, username: str, password_plain: str):
    """
    Authenticates a user against the database.
    Uses the UserRepository data-access layer.
    """
    if not db_conn:
        return None
        
    from repository import UserRepository
    hashed_pwd = hash_password(password_plain)
    user_repo = UserRepository(db_conn)
    try:
        return user_repo.authenticate_user(username.strip(), hashed_pwd)
    except Exception as e:
        print(f"Error during user authentication: {e}")
        return None
