# CookBook – Recipe Management System

A full-stack recipe management platform for creating, browsing, and discovering recipes. Users can register, log in, upload recipes with images, associate ingredients with quantities, and explore a shared recipe collection using filters for ingredients, allergens, appliances, cooking time, and calories.

**Live Demo:** https://cookbook-flxf.onrender.com

## Architecture

```text
┌────────────────────────┐   JSON over HTTP    ┌──────────────────────────┐
│ Frontend               │ ──────────────────► │ FastAPI REST API         │
│ HTML + CSS + JavaScript│ ◄────────────────── │ JWT auth · validation    │
│ ES modules, no build   │                     │ SQLAlchemy · uploads     │
└────────────────────────┘                     └────────────┬─────────────┘
                                                           │
                                                           ▼
                                                ┌──────────────────────────┐
                                                │ Relational Database      │
                                                │ PostgreSQL (production)  │
                                                │ SQLite (local)           │
                                                │ MySQL 8 (supported)      │
                                                └──────────────────────────┘
```

### Production

- **Application:** https://cookbook-flxf.onrender.com
- **API:** Served under `/api` by the application
- **API Documentation:** `/docs`
- **Database:** PostgreSQL on Render (when configured)
- **Health Check:** `/api/health`

| Layer | Technology |
|---|---|
| Frontend | Vanilla HTML, CSS and JavaScript (ES modules), responsive layouts, no build step |
| API | Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0 |
| Authentication | PyJWT, bcrypt password hashing, login rate limiting |
| Database | PostgreSQL in production, SQLite locally, MySQL 8 supported |
| Migrations | Alembic |
| Tests / CI | pytest, GitHub Actions |
| Hosting | Render, Blueprint-based deployment, native Python (no Docker) |

## Features

- User registration, login and logout with JWT-based authentication and graceful expired-session handling.
- Complete recipe CRUD operations, including creating, viewing, editing and deleting recipes.
- Owner-based authorization: only recipe creators can modify or delete their recipes.
- Recipe image uploads supporting PNG, JPEG, GIF and WebP.
- Shared ingredient catalogue with ingredients linked to recipes through quantities and amounts.
- Advanced server-side search and filtering:
  - Text-based recipe search.
  - Ingredient filtering (recipes must contain all selected ingredients).
  - Allergen exclusion.
  - Appliance and equipment filtering.
  - Maximum cooking time.
  - Maximum calorie limits.
- Paginated recipe results.
- Separate **All Recipes** (public collection) and **My Recipes** views.
- Responsive interface with accessible forms, labels, ARIA live regions and keyboard support.
- Interactive API documentation through FastAPI's `/docs` endpoint.

## Project Structure

```text
backend/
  main.py              API entry point and frontend serving
  config.py            Environment-based application settings
  models.py            User, Recipe, Ingredient, RecipeIngredient
  schemas.py           Pydantic request/response models and validation
  auth.py              Password hashing and JWT helpers
  ratelimit.py         Login throttling
  routers/
    auth.py            Authentication endpoints
    recipes.py         Recipe CRUD, search and filtering
    ingredients.py     Ingredient catalogue endpoints
    uploads.py         Image upload endpoints
  seed.py              Demo data loader
  seed_data/
    recipes.json       Sample recipe data
    images/            Generated recipe illustrations

alembic/
  migrations/          Database schema migrations

frontend/
  pages/               HTML pages
  css/
    base.css           Shared styles
    app.css            Application styles
  js/
    api.js             Fetch wrapper and API communication
    ui.js              Shared UI helpers
    ...                Page-specific JavaScript modules

scripts/
  generate_seed_images.py

tests/
  ...                  Authentication, recipes, filters,
                       ingredients, uploads, seed and pages

render.yaml
render.with-database.yaml
.python-version
.github/workflows/
  ci.yml
```

## Getting Started

### Prerequisites

- Python 3.10+ (Python 3.12 recommended).
- Git.
- pip and Python virtual environment support.

### Local Setup (Windows)

```bash
git clone https://github.com/pavithra-ayeram/recipe-website.git
cd recipe-website

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and configure your `SECRET_KEY`.

Create the database tables:

```bash
alembic upgrade head
```

Optionally, load demo data:

```bash
python -m backend.seed
```

Start the application:

```bash
uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000.

API documentation: http://127.0.0.1:8000/docs.

### Local Setup (Linux / macOS)

```bash
git clone https://github.com/pavithra-ayeram/recipe-website.git
cd recipe-website

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env

# Configure SECRET_KEY in .env
alembic upgrade head
python -m backend.seed

uvicorn backend.main:app --reload
```

## Demo Data

The optional seed command:

```bash
python -m backend.seed
```

Loads:

- 2 demo users.
- 12 sample recipes.
- Approximately 60 ingredients.
- Recipe images and complete ingredient lists with quantities.
- Cooking time, servings, calories, appliances and allergens.
- Step-by-step cooking instructions.

The seed operation is idempotent: it avoids duplicating existing records and restores missing image files.

Sample filtering scenarios include:

- Avoid allergen: peanut.
- Appliance: blender.
- Maximum cooking time: 15 minutes.

**Image note:** The bundled recipe images are illustrations generated using `scripts/generate_seed_images.py`, rather than photographs. The script requires Pillow.

To generate the images:

```bash
pip install Pillow
python scripts/generate_seed_images.py
```

Real photographs can replace the illustrations using the existing filenames. Remove the old copies from the upload directory and rerun the seed command to restore the replacements.

## Configuration

All application settings are controlled through environment variables. See `.env.example` for the complete configuration.

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | Application environment; production requires `SECRET_KEY` |
| `SECRET_KEY` | Random per run (development only) | JWT signing key; mandatory in production |
| `DATABASE_URL` | Local SQLite file | Database connection string; PostgreSQL, SQLite or MySQL |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | JWT access token lifetime |
| `UPLOAD_DIR` | `./uploads` | Directory for uploaded images |
| `MAX_UPLOAD_MB` | `5` | Maximum permitted image upload size |
| `CORS_ORIGINS` | None | Allowed origins when frontend and backend are hosted separately |
| `LOGIN_MAX_ATTEMPTS` | `5` | Maximum login attempts |
| `LOGIN_WINDOW_SECONDS` | `900` | Login rate-limit window in seconds |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` | Trusted forwarded IPs behind reverse proxies |
| `SEED_DEMO_DATA` | Off | Set to `true` to load demo data during startup |
| `RESET_LEGACY_SCHEMA` | Off | One-time deletion of legacy schema tables when explicitly enabled |

### Database Configuration

SQLite is used by default for local development.

Example MySQL connection:

```env
DATABASE_URL=mysql+pymysql://user:pass@host/db?charset=utf8mb4
```

PostgreSQL can be configured through the corresponding SQLAlchemy connection URL.

## API Reference

All endpoints are prefixed with `/api`.

Interactive API documentation is available at `/docs`.

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| POST | `/signup` | Public | Register a new account |
| POST | `/login` | Public | Authenticate and receive a JWT |
| GET | `/me` | Bearer token | Retrieve the current user |
| GET | `/recipes` | Optional | Retrieve, search and filter recipes |
| GET | `/recipes/{id}` | Public | Retrieve an individual recipe |
| POST | `/recipes` | Required | Create a recipe |
| PUT | `/recipes/{id}` | Owner only | Update a recipe |
| DELETE | `/recipes/{id}` | Owner only | Delete a recipe |
| GET | `/ingredients` | Public | Browse ingredients with optional search and category filters |
| POST | `/ingredients` | Required | Add an ingredient |
| PUT | `/ingredients/{id}` | Creator only | Update an ingredient |
| DELETE | `/ingredients/{id}` | Creator only | Delete an unused ingredient |
| POST | `/uploads/image` | Required | Upload a recipe image |
| GET | `/health` | Public | Application liveness and database health check |

### Recipe Search and Filtering

The `GET /api/recipes` endpoint supports the following query parameters:

| Parameter | Description |
|---|---|
| `q` | Search recipes by text |
| `ingredients` | Filter by required ingredients; all selected ingredients must match |
| `exclude_allergens` | Exclude recipes containing specified allergens |
| `devices` | Filter by required appliances |
| `max_time` | Maximum cooking time |
| `max_calories` | Maximum calorie count |
| `mine` | Restrict results to the authenticated user's recipes |
| `skip` | Number of results to skip |
| `limit` | Maximum number of results returned |

Multiple filters can be combined to narrow down recipe results.

### Image Uploads

`POST /api/uploads/image`

Supported formats:

- PNG
- JPEG
- GIF
- WebP

Successful uploads return an image URL:

```json
{
  "url": "/uploads/..."
}
```

## Tests

The project uses pytest for backend testing.

### Setup

```bash
pip install -r requirements-dev.txt
```

### Run Tests

```bash
pytest
```

The test suite covers:

- User authentication and authorization.
- Recipe creation, retrieval, updating and deletion.
- Recipe ownership permissions.
- Ingredient management.
- Search and filtering combinations.
- Image upload validation.
- Demo data seeding.
- Frontend page serving.

### Continuous Integration

GitHub Actions runs automated checks on every push, including:

- Backend pytest suite.
- Database migrations against a fresh database.
- Frontend JavaScript syntax checks.

## Deployment

CookBook is deployed on Render using native Python services without Docker.

The repository includes two deployment configurations:

| File | Purpose |
|---|---|
| `render.yaml` | Standard Render deployment configuration |
| `render.with-database.yaml` | Deployment configuration with a managed database |

### Deploy Your Own Instance

1. Push the repository to GitHub.
2. Create a new Blueprint on Render.
3. Connect your GitHub repository.
4. Select the appropriate Render Blueprint configuration.
5. Configure environment variables, including `SECRET_KEY` and `DATABASE_URL`.
6. Configure upload storage and other production settings.
7. Deploy the application.
8. Verify the deployment through `/api/health` and `/docs`.

### Production Considerations

- Always configure a strong, persistent `SECRET_KEY` in production.
- Use PostgreSQL or another persistent database for production data.
- Configure persistent storage or external object storage for uploaded images if they need to survive redeployments.
- Keep demo data seeding disabled unless explicitly required.
- Review the legacy schema reset setting before enabling it.
- Configure trusted proxy IP forwarding appropriately when running behind Render's reverse proxy.

---

**Repository:** https://github.com/pavithra-ayeram/recipe-website

**Live Demo:** https://cookbook-flxf.onrender.com