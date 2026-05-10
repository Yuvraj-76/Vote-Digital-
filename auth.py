from passlib.context import CryptContext
from fastapi import Request, HTTPException, status
from functools import wraps

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def is_voter_logged_in(request: Request):
    return request.session.get("role") == "voter" and "user_id" in request.session

def is_admin_logged_in(request: Request):
    return request.session.get("role") == "admin" and "admin_id" in request.session
