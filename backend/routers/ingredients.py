from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import get_current_user
from ..database import get_db
from ..utils import escape_like, normalise_name

router = APIRouter(prefix="/ingredients", tags=["ingredients"])


def _get_or_404(db: Session, ingredient_id: int) -> models.Ingredient:
    ingredient = db.get(models.Ingredient, ingredient_id)
    if ingredient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ingredient not found")
    return ingredient


def _require_owner(ingredient: models.Ingredient, user: models.User) -> None:
    if ingredient.created_by != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only change ingredients you created")


@router.get("", response_model=list[schemas.IngredientOut])
def list_ingredients(
    q: Optional[str] = Query(default=None, max_length=100),
    category: Optional[str] = Query(default=None, max_length=50),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Ingredient)
    if q and q.strip():
        pattern = f"%{escape_like(normalise_name(q))}%"
        stmt = stmt.where(models.Ingredient.name.like(pattern, escape="/"))
    if category and category.strip():
        stmt = stmt.where(models.Ingredient.category == category.strip().lower())
    stmt = stmt.order_by(models.Ingredient.name).offset(skip).limit(limit)
    return db.scalars(stmt).all()


@router.get("/{ingredient_id}", response_model=schemas.IngredientOut)
def read_ingredient(ingredient_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, ingredient_id)


@router.post("", response_model=schemas.IngredientOut, status_code=status.HTTP_201_CREATED)
def create_ingredient(
    payload: schemas.IngredientCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if db.scalar(select(models.Ingredient).where(models.Ingredient.name == payload.name)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ingredient already exists")
    ingredient = models.Ingredient(
        name=payload.name, category=payload.category, created_by=current_user.id
    )
    db.add(ingredient)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ingredient already exists")
    db.refresh(ingredient)
    return ingredient


@router.put("/{ingredient_id}", response_model=schemas.IngredientOut)
def update_ingredient(
    ingredient_id: int,
    payload: schemas.IngredientUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    ingredient = _get_or_404(db, ingredient_id)
    _require_owner(ingredient, current_user)
    clash = db.scalar(
        select(models.Ingredient).where(
            models.Ingredient.name == payload.name, models.Ingredient.id != ingredient_id
        )
    )
    if clash:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ingredient already exists")
    ingredient.name = payload.name
    ingredient.category = payload.category
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ingredient already exists")
    db.refresh(ingredient)
    return ingredient


@router.delete("/{ingredient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ingredient(
    ingredient_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    ingredient = _get_or_404(db, ingredient_id)
    _require_owner(ingredient, current_user)
    used_by = db.scalar(
        select(func.count()).select_from(models.RecipeIngredient).where(
            models.RecipeIngredient.ingredient_id == ingredient_id
        )
    )
    if used_by:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Ingredient is used by {used_by} recipe(s) and cannot be deleted"
        )
    db.delete(ingredient)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
