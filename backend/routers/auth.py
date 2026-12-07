from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..database import get_db
from ..ratelimit import login_limiter

router = APIRouter(tags=["auth"])


def _authenticate(db: Session, request: Request, email: str, password: str) -> schemas.Token:
    email = email.strip().lower()
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{email}"

    login_limiter.check(key)
    user = db.scalar(select(models.User).where(models.User.email == email))
    if user is None or not verify_password(password, user.hashed_password):
        login_limiter.register_failure(key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    login_limiter.reset(key)
    return schemas.Token(access_token=create_access_token(str(user.id)))


@router.post("/signup", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def signup(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.scalar(select(models.User).where(models.User.email == payload.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    if db.scalar(
        select(models.User).where(func.lower(models.User.username) == payload.username.lower())
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username is already taken")

    user = models.User(
        email=payload.email,
        username=payload.username,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # lost a race with a concurrent signup
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email or username is already registered")
    db.refresh(user)
    return user


@router.post("/login", response_model=schemas.Token)
def login(payload: schemas.UserLogin, request: Request, db: Session = Depends(get_db)):
    return _authenticate(db, request, payload.email, payload.password)


@router.post("/token", response_model=schemas.Token, include_in_schema=True)
def login_for_swagger(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2 form login used by the Authorize button in /docs (username = email)."""
    return _authenticate(db, request, form.username, form.password)


@router.get("/me", response_model=schemas.UserOut)
def read_me(current_user: models.User = Depends(get_current_user)):
    return current_user
