from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.schemas import TokenResponse, UserCreate, UserResponse
from app.core.security import create_token, hash_password, verify_password
from app.db.models import User
from app.db.session import get_db

from app.auth.schemas import GoogleLogin, TokenResponse, UserCreate, UserResponse
from app.core.google import verify_google_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    email = data.email.lower()

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(status_code=409, detail="This email is already registered")

    user = User(
        full_name=data.full_name,
        email=email,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return user

@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    error = HTTPException(status_code=401, detail="Wrong email or password")

    user = db.query(User).filter(User.email == form.username.lower()).first()
    if user is None or user.hashed_password is None:
        raise error

    if not verify_password(form.password, user.hashed_password):
        raise error

    return {"access_token": create_token(user.id)}


@router.get("/me", response_model=UserResponse)
def get_profile(user: User = Depends(get_current_user)):
    return user

@router.post("/google", response_model=TokenResponse)
def google_login(data: GoogleLogin, db: Session = Depends(get_db)):
    info = verify_google_token(data.credential)
    if info is None:
        raise HTTPException(status_code=401, detail="Google login failed. Try again.")

    user = db.query(User).filter(User.google_id == info["sub"]).first()

    if user is None:
        email = info["email"].lower()

        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="This email already has an account. Log in with your password.",
            )

        user = User(
            full_name=info.get("name", email)[:100],
            email=email,
            google_id=info["sub"],
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    return {"access_token": create_token(user.id)}