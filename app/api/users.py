from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from app.database.session import get_db
from app.models.user import User
from app.auth.dependencies import get_current_user
from app.schemas.auth import UserOut

router = APIRouter(prefix="/api/users", tags=["users"])


class UserUpdateRequest(BaseModel):
    name: str
    email: EmailStr


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return user


@router.put("/me", response_model=UserOut)
def update_me(payload: UserUpdateRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    existing = db.query(User).filter(User.email == payload.email, User.id != user.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="That email is already in use by another account")

    user.name = payload.name
    user.email = payload.email
    db.commit()
    db.refresh(user)
    return user


@router.delete("/me")
def delete_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(user)
    db.commit()
    return {"message": "Account deleted"}