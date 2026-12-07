"""CookBook - FastAPI application.

One process serves both the JSON API (under /api) and the static frontend:

    uvicorn backend.main:app --reload
"""
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler as default_http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings
from .database import engine
from .routers import auth, ingredients, recipes, uploads

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
PAGES_DIR = FRONTEND_DIR / "pages"

settings.upload_dir.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="CookBook API",
    version="1.0.0",
    description="Recipe management: accounts, recipes, ingredients, search and filtering.",
)

# The frontend is served from the same origin, so CORS is only needed if you host it elsewhere.
if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

_CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; script-src 'self'; connect-src 'self'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    # Swagger UI loads scripts from a CDN, so leave the docs pages out of the CSP.
    if not request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        response.headers.setdefault("Content-Security-Policy", _CSP)
    return response


# ------------------------------------------------------------------ API routes
app.include_router(auth.router, prefix="/api")
app.include_router(recipes.router, prefix="/api")
app.include_router(ingredients.router, prefix="/api")
app.include_router(uploads.router, prefix="/api")


@app.get("/api/health", tags=["meta"])
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}


# ------------------------------------------------------------- static frontend
app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")
app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


def _register_page(path: str, filename: str) -> None:
    def page():
        return FileResponse(PAGES_DIR / filename)

    app.add_api_route(path, page, methods=["GET"], include_in_schema=False)


for _path, _file in {
    "/": "index.html",
    "/login": "login.html",
    "/signup": "signup.html",
    "/recipes": "recipes.html",
    "/recipes/{recipe_id:int}": "recipe.html",
    "/add-recipe": "add-recipe.html",
    "/add-ingredient": "add-ingred.html",
}.items():
    _register_page(_path, _file)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Friendly HTML 404 page for browsers; JSON for the API and for scripts."""
    wants_html = "text/html" in request.headers.get("accept", "")
    if exc.status_code == 404 and wants_html and not request.url.path.startswith("/api"):
        return FileResponse(PAGES_DIR / "404.html", status_code=404)
    return await default_http_exception_handler(request, exc)
