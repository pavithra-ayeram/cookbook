import re

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend import models
from backend.database import Base
from backend.seed import IMAGES_DIR, load_data, seed


def _session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False)()


def test_seed_data_files_are_consistent():
    data = load_data()
    titles = [r["title"] for r in data["recipes"]]
    assert len(titles) == len(set(titles)) >= 10
    for recipe in data["recipes"]:
        assert (IMAGES_DIR / recipe["image"]).exists(), recipe["image"]
        # must satisfy the same pattern the API enforces on image_url, or editing would fail
        assert re.fullmatch(r"/uploads/[A-Za-z0-9]+\.(png|jpg|gif|webp)", "/uploads/" + recipe["image"])
        assert len(recipe["ingredients"]) >= 3


def test_seed_creates_recipes_with_ingredients_and_images(tmp_path):
    db = _session()
    result = seed(db, upload_dir=tmp_path)
    assert result["recipes_created"] == result["recipes_total"]

    recipes = db.scalars(select(models.Recipe)).all()
    assert len(recipes) == result["recipes_total"]
    for recipe in recipes:
        assert recipe.ingredient_links, recipe.title
        assert recipe.image_url and (tmp_path / recipe.image_url.split("/")[-1]).exists()
        assert all(link.quantity for link in recipe.ingredient_links)
    assert db.scalar(select(func.count(models.Ingredient.id))) > 30


def test_seed_is_idempotent_and_restores_missing_images(tmp_path):
    db = _session()
    seed(db, upload_dir=tmp_path)
    count = db.scalar(select(func.count(models.Recipe.id)))
    for image in tmp_path.iterdir():
        image.unlink()

    again = seed(db, upload_dir=tmp_path)
    assert again["recipes_created"] == 0
    assert db.scalar(select(func.count(models.Recipe.id))) == count
    assert len(list(tmp_path.iterdir())) == count      # images were copied back
