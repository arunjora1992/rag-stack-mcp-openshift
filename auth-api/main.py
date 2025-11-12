import os
import time
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt

SECRET = os.getenv("AUTH_SECRET", "change-me")
ADMIN_USER = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASSWORD", "admin123")
TOKEN_TTL = int(os.getenv("TOKEN_TTL", "86400"))

app = FastAPI(title="Auth API")

origins = [
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://192.168.29.3:8080"  # your host LAN access
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class LoginBody(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    token: str
    expires_in: int

security = HTTPBearer(auto_error=False)

def create_token(sub: str) -> str:
    now = int(time.time())
    payload = {"sub": sub, "iat": now, "exp": now + TOKEN_TTL}
    return jwt.encode(payload, SECRET, algorithm="HS256")

def verify_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET, algorithms=["HS256"])
    except Exception:
        return None

@app.post("/auth/login", response_model=TokenOut)
def login(body: LoginBody):
    if body.username == ADMIN_USER and body.password == ADMIN_PASS:
        token = create_token(body.username)
        return {"token": token, "expires_in": TOKEN_TTL}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/auth/verify")
def verify(creds: HTTPAuthorizationCredentials = Depends(security)):
    if not creds:
        raise HTTPException(status_code=401, detail="Missing token")
    payload = verify_token(creds.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    return {"ok": True, "sub": payload["sub"]}
