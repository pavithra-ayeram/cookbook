"""Load demo accounts, ingredients and recipes (with photos):

    python -m backend.seed

Safe to run repeatedly: existing users/recipes/ingredients are left alone, anything missing
(including image files, e.g. after wiping the uploads folder) is added.

Data lives in backend/seed_data/recipes.json and backend/seed_data/images/.
Demo logins (development only!):  demo@example.com / demo12345  and  maria@example.com / demo12345
"""
import json
import shutil
from datetime import timedelta
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .auth import hash_password
from .config import settings
from .database import SessionLocal
from .utils import normalise_name, pack_tags, utcnow

SEED_DIR = Path(__file__).resolve().parent / "seed_data"
IMAGES_DIR = SEED_DIR / "images"


def load_data() -> dict:
    return json.loads((SEED_DIR / "recipes.json").read_text(encoding="utf-8"))


def _get_or_create_user(db: Session, spec: dict) -> models.User:
    user = db.scalar(select(models.User).where(models.User.email == spec["email"]))
    if user is None:
        user = models.User(
            email=spec["email"],
            username=spec["username"],
            hashed_password=hash_password(spec["password"]),
        )
        db.add(user)
        db.flush()
    return user


def _get_or_create_ingredient(
    db: Session, name: str, category: Optional[str], user: models.User
) -> models.Ingredient:
    name = normalise_name(name)
    ingredient = db.scalar(select(models.Ingredient).where(models.Ingredient.name == name))
    if ingredient is None:
        ingredient = models.Ingredient(name=name, category=category, created_by=user.id)
        db.add(ingredient)
        db.flush()
    elif ingredient.category is None and category:
        ingredient.category = category
    return ingredient


def _install_image(filename: Optional[str], upload_dir: Path) -> Optional[str]:
    """Copy a bundled image into the uploads folder; return the public URL (or None)."""
    if not filename:
        return None
    source = IMAGES_DIR / filename
    if not source.exists():
        return None
    destination = upload_dir / filename
    if not destination.exists():
        shutil.copyfile(source, destination)
    return f"/uploads/{filename}"


def seed(db: Session, upload_dir: Optional[Path] = None) -> dict:
    """Insert the demo data. Returns counts of what was newly created."""
    upload_dir = Path(upload_dir or settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    data = load_data()

    users_before = db.query(models.User).count()
    users = {spec["username"]: _get_or_create_user(db, spec) for spec in data["users"]}

    created = 0
    now = utcnow()
    for index, spec in enumerate(data["recipes"]):
        owner = users[spec["owner"]]
        image_url = _install_image(spec.get("image"), upload_dir)  # also restores missing files

        already = db.scalar(
            select(models.Recipe.id).where(
                models.Recipe.title == spec["title"], models.Recipe.owner_id == owner.id
            )
        )
        if already:
            continue

        # Stagger creation times so the newest-first list looks natural.
        stamp = now - timedelta(hours=index * 9)
        recipe = models.Recipe(
            title=spec["title"],
            description=spec["description"],
            instructions=spec["instructions"],
            cooking_time=spec["cooking_time"],
            servings=spec["servings"],
            calories=spec["calories"],
            devices=pack_tags(spec["devices"]),
            allergens=pack_tags(spec["allergens"]),
            image_url=image_url,
            owner_id=owner.id,
            created_at=stamp,
            updated_at=stamp,
        )
        db.add(recipe)
        db.flush()
        seen = set()
        for position, item in enumerate(spec["ingredients"]):
            name = normalise_name(item["name"])
            if name in seen:
                continue
            seen.add(name)
            ingredient = _get_or_create_ingredient(db, name, item.get("category"), owner)
            recipe.ingredient_links.append(
                models.RecipeIngredient(
                    ingredient=ingredient, quantity=item.get("quantity"), position=position
                )
            )
        created += 1

    db.commit()
    return {
        "users_created": db.query(models.User).count() - users_before,
        "recipes_created": created,
        "recipes_total": len(data["recipes"]),
    }


def main() -> None:
    with SessionLocal() as db:
        result = seed(db)
    if result["recipes_created"] or result["users_created"]:
        print(
            f"Seeded {result['recipes_created']} recipe(s) and {result['users_created']} user(s). "
            "Log in with demo@example.com / demo12345 (or maria@example.com)."
        )
    else:
        print("Demo data already present - nothing new to add.")


if __name__ == "__main__":
    main()
