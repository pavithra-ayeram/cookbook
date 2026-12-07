from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .. import models, schemas
from ..auth import get_current_user, get_optional_user
from ..database import get_db
from ..utils import as_utc, escape_like, normalise_name, pack_tags, unpack_tags
from .uploads import delete_upload_if_unused

router = APIRouter(prefix="/recipes", tags=["recipes"])

# Eager-load everything serialize() touches so list queries do not trigger N+1 lookups.
_EAGER = (
    selectinload(models.Recipe.ingredient_links).selectinload(models.RecipeIngredient.ingredient),
    selectinload(models.Recipe.owner),
)


def serialize(recipe: models.Recipe) -> schemas.RecipeOut:
    return schemas.RecipeOut(
        id=recipe.id,
        title=recipe.title,
        description=recipe.description,
        instructions=recipe.instructions,
        cooking_time=recipe.cooking_time,
        servings=recipe.servings,
        calories=recipe.calories,
        devices=unpack_tags(recipe.devices),
        allergens=unpack_tags(recipe.allergens),
        image_url=recipe.image_url,
        created_at=as_utc(recipe.created_at),
        updated_at=as_utc(recipe.updated_at),
        owner_id=recipe.owner_id,
        owner_username=recipe.owner.username if recipe.owner else None,
        ingredients=[
            schemas.RecipeIngredientOut(
                id=link.ingredient.id,
                name=link.ingredient.name,
                category=link.ingredient.category,
                quantity=link.quantity,
            )
            for link in recipe.ingredient_links
        ],
    )


def _get_recipe(db: Session, recipe_id: int) -> models.Recipe:
    recipe = db.scalar(
        select(models.Recipe).options(*_EAGER).where(models.Recipe.id == recipe_id)
    )
    if recipe is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Recipe not found")
    return recipe


def _require_owner(recipe: models.Recipe, user: models.User) -> None:
    if recipe.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only change your own recipes")


def _apply_fields(recipe: models.Recipe, payload: schemas.RecipeCreate) -> None:
    recipe.title = payload.title
    recipe.description = payload.description
    recipe.instructions = payload.instructions
    recipe.cooking_time = payload.cooking_time
    recipe.servings = payload.servings
    recipe.calories = payload.calories
    recipe.devices = pack_tags(payload.devices)
    recipe.allergens = pack_tags(payload.allergens)
    recipe.image_url = payload.image_url


def _set_ingredients(
    db: Session,
    recipe: models.Recipe,
    items: list[schemas.RecipeIngredientIn],
    user: models.User,
) -> None:
    """Replace the recipe's ingredient list, creating unknown ingredients on the fly."""
    recipe.ingredient_links.clear()
    db.flush()  # make sure the old rows are gone before re-inserting the same keys

    seen: set[str] = set()
    for position, item in enumerate(items):
        if item.name in seen:
            continue
        seen.add(item.name)
        ingredient = db.scalar(select(models.Ingredient).where(models.Ingredient.name == item.name))
        if ingredient is None:
            ingredient = models.Ingredient(name=item.name, created_by=user.id)
            db.add(ingredient)
            db.flush()
        recipe.ingredient_links.append(
            models.RecipeIngredient(
                ingredient=ingredient, quantity=item.quantity, position=position
            )
        )


def _commit_or_409(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Could not save the recipe, please try again")


@router.get("", response_model=schemas.RecipeList)
def list_recipes(
    q: Optional[str] = Query(default=None, max_length=100, description="Search title/description"),
    ingredients: list[str] = Query(default=[], description="Must contain ALL of these"),
    exclude_allergens: list[str] = Query(default=[], description="Hide recipes containing any of these"),
    devices: list[str] = Query(default=[], description="Must use ALL of these appliances"),
    max_time: Optional[int] = Query(default=None, ge=1),
    max_calories: Optional[int] = Query(default=None, ge=0),
    mine: bool = False,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
    user: Optional[models.User] = Depends(get_optional_user),
):
    if mine and user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Log in to see your recipes",
            headers={"WWW-Authenticate": "Bearer"},
        )

    conditions = []
    if mine:
        conditions.append(models.Recipe.owner_id == user.id)

    if q and q.strip():
        pattern = f"%{escape_like(q.strip().lower())}%"
        conditions.append(
            or_(
                func.lower(models.Recipe.title).like(pattern, escape="/"),
                func.lower(models.Recipe.description).like(pattern, escape="/"),
            )
        )

    for name in {normalise_name(i) for i in ingredients if normalise_name(i)}:
        pattern = f"%{escape_like(name)}%"
        conditions.append(
            models.Recipe.ingredient_links.any(
                models.RecipeIngredient.ingredient.has(
                    models.Ingredient.name.like(pattern, escape="/")
                )
            )
        )

    for allergen in {normalise_name(a) for a in exclude_allergens if normalise_name(a)}:
        # Substring match on purpose: when avoiding an allergen, hiding too much is safer
        # than hiding too little ("peanut" must also hide recipes tagged "peanuts").
        name_pattern = f"%{escape_like(allergen)}%"
        conditions.append(~models.Recipe.allergens.like(name_pattern, escape="/"))
        conditions.append(
            ~models.Recipe.ingredient_links.any(
                models.RecipeIngredient.ingredient.has(
                    models.Ingredient.name.like(name_pattern, escape="/")
                )
            )
        )

    for device in {normalise_name(d) for d in devices if normalise_name(d)}:
        conditions.append(models.Recipe.devices.like(f"%,{escape_like(device)},%", escape="/"))

    if max_time is not None:
        conditions.append(models.Recipe.cooking_time <= max_time)
    if max_calories is not None:
        conditions.append(models.Recipe.calories <= max_calories)

    count_stmt = select(func.count(models.Recipe.id))
    list_stmt = select(models.Recipe).options(*_EAGER)
    if conditions:
        count_stmt = count_stmt.where(*conditions)
        list_stmt = list_stmt.where(*conditions)

    total = db.scalar(count_stmt) or 0
    list_stmt = (
        list_stmt.order_by(models.Recipe.created_at.desc(), models.Recipe.id.desc())
        .offset(skip)
        .limit(limit)
    )
    recipes = db.scalars(list_stmt).all()
    return schemas.RecipeList(
        items=[serialize(r) for r in recipes], total=total, skip=skip, limit=limit
    )


@router.get("/{recipe_id}", response_model=schemas.RecipeOut)
def read_recipe(recipe_id: int, db: Session = Depends(get_db)):
    return serialize(_get_recipe(db, recipe_id))


@router.post("", response_model=schemas.RecipeOut, status_code=status.HTTP_201_CREATED)
def create_recipe(
    payload: schemas.RecipeCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    recipe = models.Recipe(owner_id=current_user.id)
    _apply_fields(recipe, payload)
    db.add(recipe)
    db.flush()
    _set_ingredients(db, recipe, payload.ingredients, current_user)
    recipe_id = recipe.id
    _commit_or_409(db)
    return serialize(_get_recipe(db, recipe_id))


@router.put("/{recipe_id}", response_model=schemas.RecipeOut)
def update_recipe(
    recipe_id: int,
    payload: schemas.RecipeCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    recipe = _get_recipe(db, recipe_id)
    _require_owner(recipe, current_user)
    old_image = recipe.image_url
    _apply_fields(recipe, payload)
    _set_ingredients(db, recipe, payload.ingredients, current_user)
    _commit_or_409(db)
    if old_image and old_image != payload.image_url:
        delete_upload_if_unused(db, old_image)
    return serialize(_get_recipe(db, recipe_id))


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipe(
    recipe_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    recipe = _get_recipe(db, recipe_id)
    _require_owner(recipe, current_user)
    image_url = recipe.image_url
    db.delete(recipe)
    db.commit()
    delete_upload_if_unused(db, image_url)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
