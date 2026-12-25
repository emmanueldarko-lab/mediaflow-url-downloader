from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models import User
from app.schemas.auth import RegisterIn, LoginIn, TokenOut, UserOut
from app.core.security import hash_password, verify_password, create_access_token
from app.api.deps import current_user
router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register", response_model=TokenOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.query(User).filter(User.email == email).first(): raise HTTPException(409, "An account with this email already exists.")
    user = User(username=data.username.strip(), email=email, password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token": create_access_token(user.id, user.role), "user": user}

@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user or not verify_password(data.password, user.password_hash): raise HTTPException(401, "Invalid email or password.")
    if not user.is_active: raise HTTPException(403, "This account has been suspended.")
    return {"access_token": create_access_token(user.id, user.role), "user": user}

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)): return user

@router.post("/logout")
def logout(user: User = Depends(current_user)):
    # Access tokens are short-lived. A production deployment should add rotating,
    # server-side refresh-token revocation before exposing long-lived sessions.
    return {"success": True, "message": "Signed out on this device. Discard the access token."}
