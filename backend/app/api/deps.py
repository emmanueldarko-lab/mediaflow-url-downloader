from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models import User
from app.core.security import decode_token
bearer = HTTPBearer(auto_error=False)
def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    if not credentials: raise HTTPException(401, "Authentication required.")
    payload = decode_token(credentials.credentials)
    user = db.query(User).filter(User.id == payload["sub"], User.is_active == True).first()
    if not user: raise HTTPException(401, "Account is unavailable.")
    return user
def optional_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    """Resolve the user if a valid token is supplied, otherwise return None (anonymous download)."""
    if not credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
    except Exception:
        return None
    return db.query(User).filter(User.id == payload.get("sub"), User.is_active == True).first()


def admin_user(user: User = Depends(current_user)):
    if user.role != "admin": raise HTTPException(403, "Administrator access required.")
    return user
