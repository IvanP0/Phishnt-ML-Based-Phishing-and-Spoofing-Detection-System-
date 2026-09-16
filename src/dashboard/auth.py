import bcrypt
from datetime import datetime, timezone, timedelta
import jwt
import os 
from cryptography.fernet import Fernet


def hash_password(password: str) -> str:

    pass_as_bytes = password.encode()
    hashed = bcrypt.hashpw(pass_as_bytes, bcrypt.gensalt(14))

    return hashed.decode()

def verify_password(password: str, hashed: str) -> bool:
    pass_as_b, hash_as_b = password.encode(), hashed.encode()

    return bcrypt.checkpw(pass_as_b, hash_as_b)

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta

    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)

    to_encode.update({"exp": expire})
    try:
        encoded_jwt = jwt.encode(to_encode, os.getenv("SECRET_KEY"), algorithm=os.getenv("ALGORITHM"))
        
    except Exception as e:
        return None

    return encoded_jwt

def imap_encrypt(password: str) -> str:
    key = Fernet(os.getenv("IMAP_ENCRYPTION_KEY").encode())
    token = key.encrypt(password.encode())
    return token.decode()

def imap_decrypt(token: str) -> str:
    key = Fernet(os.getenv("IMAP_ENCRYPTION_KEY").encode())
    password = key.decrypt(token.encode())
    return password.decode()