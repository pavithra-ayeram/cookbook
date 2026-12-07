"""Pydantic request/response models. All input limits live here, server-side."""
import re
from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from .utils import normalise_name

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")
MAX_TAGS = 10
MAX_TAG_LENGTH = 20

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Instructions = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]


def _clean_tags(values: list[str]) -> list[str]:
    cleaned: list[str] = []
    for raw in values:
        for part in str(raw).split(","):
            tag = " ".join(part.strip().lower().split())
            if not tag:
                continue
            if len(tag) > MAX_TAG_LENGTH:
                raise ValueError(f"Each item must be {MAX_TAG_LENGTH} characters or fewer")
            if tag not in cleaned:
                cleaned.append(tag)
    if len(cleaned) > MAX_TAGS:
        raise ValueError(f"At most {MAX_TAGS} items are allowed")
    return cleaned


# --------------------------------------------------------------------- users
class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str = Field(min_length=8, max_length=72)

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("username")
    @classmethod
    def _check_username(cls, value: str) -> str:
        value = value.strip()
        if not USERNAME_RE.match(value):
            raise ValueError(
                "Username must be 3-50 characters: letters, numbers, dots, dashes or underscores"
            )
        return value

    @field_validator("password")
    @classmethod
    def _check_password_bytes(cls, value: str) -> str:
        # bcrypt only uses the first 72 bytes, so refuse anything longer.
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes long")
        return value


class UserLogin(BaseModel):
    email: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------- ingredients
class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: Optional[str] = Field(default=None, max_length=50)

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        value = normalise_name(value)
        if not value:
            raise ValueError("Ingredient name is required")
        return value

    @field_validator("category")
    @classmethod
    def _clean_category(cls, value: Optional[str]) -> Optional[str]:
        return (value or "").strip().lower() or None


class IngredientUpdate(IngredientCreate):
    pass


class IngredientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: Optional[str] = None
    created_by: Optional[int] = None


# -------------------------------------------------------------------- recipes
class RecipeIngredientIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: Optional[str] = Field(default=None, max_length=100)

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        value = normalise_name(value)
        if not value:
            raise ValueError("Ingredient name is required")
        return value

    @field_validator("quantity")
    @classmethod
    def _clean_quantity(cls, value: Optional[str]) -> Optional[str]:
        return (value or "").strip() or None


class RecipeIngredientOut(BaseModel):
    id: int
    name: str
    category: Optional[str] = None
    quantity: Optional[str] = None


class RecipeCreate(BaseModel):
    title: ShortText
    description: Optional[str] = Field(default=None, max_length=500)
    instructions: Instructions
    cooking_time: int = Field(ge=1, le=10080, description="Minutes")
    servings: int = Field(default=1, ge=1, le=100)
    calories: Optional[int] = Field(default=None, ge=0, le=20000, description="kcal per serving")
    devices: list[str] = Field(default_factory=list)
    allergens: list[str] = Field(default_factory=list)
    image_url: Optional[str] = Field(default=None, max_length=255)
    ingredients: list[RecipeIngredientIn] = Field(default_factory=list, max_length=100)

    @field_validator("description")
    @classmethod
    def _clean_description(cls, value: Optional[str]) -> Optional[str]:
        return (value or "").strip() or None

    @field_validator("devices", "allergens")
    @classmethod
    def _check_tags(cls, value: list[str]) -> list[str]:
        return _clean_tags(value)

    @field_validator("image_url")
    @classmethod
    def _check_image_url(cls, value: Optional[str]) -> Optional[str]:
        value = (value or "").strip()
        if not value:
            return None
        # Only files produced by our own upload endpoint are accepted.
        if not re.fullmatch(r"/uploads/[A-Za-z0-9]+\.(png|jpg|gif|webp)", value):
            raise ValueError("Invalid image URL")
        return value


class RecipeOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    instructions: str
    cooking_time: int
    servings: int
    calories: Optional[int] = None
    devices: list[str]
    allergens: list[str]
    image_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    owner_id: int
    owner_username: Optional[str] = None
    ingredients: list[RecipeIngredientOut]


class RecipeList(BaseModel):
    items: list[RecipeOut]
    total: int
    skip: int
    limit: int
