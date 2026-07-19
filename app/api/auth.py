from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import UserRegister, UserLogin, TokenResponse, ForgotPasswordRequest, ResetPasswordRequest
from app.auth.security import hash_password, verify_password, create_access_token, create_password_reset_token, decode_access_token
from app.services.email_service import send_reset_email
from app.utils.config import settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if payload.password != payload.confirmPassword:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    # Security: role is never taken from client input. The very first
    # account created becomes admin (bootstrap); everyone after that is a
    # regular employee. Role changes after that must go through an admin.
    is_first_user = db.query(User).count() == 0
    role = UserRole.admin.value if is_first_user else UserRole.employee.value

    user = User(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Account created successfully", "user_id": user.id}


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been suspended. Contact an admin.")

    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(access_token=token, user=user)


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    # Always return the same success message regardless of whether the
    # account exists, to avoid leaking which emails are registered.
    user = db.query(User).filter(User.email == payload.email).first()
    if user:
        token = create_password_reset_token(user.id)
        reset_link = f"{settings.FRONTEND_ORIGIN}/reset-password?token={token}"
        try:
            send_reset_email(user.email, reset_link)
            print(f"[forgot-password] Reset email sent to {user.email}")
        except Exception as exc:
            # Don't leak email-sending failures to the client (would reveal
            # account existence); log server-side for debugging instead.
            print(f"[forgot-password] Could not send reset email to {user.email}: {exc}")
    else:
        print(f"[forgot-password] No account found for {payload.email} — nothing sent")
    return {"message": "If an account exists for this email, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    if payload.password != payload.confirmPassword:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    decoded = decode_access_token(payload.token)
    if not decoded or decoded.get("purpose") != "password_reset":
        raise HTTPException(status_code=400, detail="This reset link is invalid or has expired")

    user = db.query(User).filter(User.id == int(decoded["sub"])).first()
    if not user:
        raise HTTPException(status_code=400, detail="This reset link is invalid or has expired")

    user.hashed_password = hash_password(payload.password)
    db.commit()
    return {"message": "Password updated successfully"}