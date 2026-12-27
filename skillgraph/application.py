import hashlib
import logging
import os
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from neo4j.exceptions import Neo4jError, ServiceUnavailable, SessionExpired

from skillgraph.api import admin, auth, certificates, profiles, projects, tasks
from skillgraph.api.auth import current_account, get_driver
from skillgraph.config import DATABASE, ROOT, create_driver
from skillgraph.services.skill_analysis import create_client

logger = logging.getLogger(__name__)
TEMPLATES = ROOT / "templates"
HOME_PAGES = {"Admin": "/admin", "Project Manager": "/pm", "Employee": "/employee"}
# Bookmarks and open tabs from before the addresses were shortened.
OLD_PAGES = {"login": "/login", "admin": "/admin", "pm-dashboard": "/pm", "index": "/employee"}


def read_version():
    """Identify the deployed files, so that pages opened before an update can ask for a reload."""
    digest = hashlib.sha256()
    for folder in ("skillgraph", "static", "templates"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and path.suffix != ".pyc":
                digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


APP_VERSION = read_version()


@asynccontextmanager
async def lifespan(app: FastAPI):
    driver = create_driver()
    gemini = None
    app.state.driver = driver
    try:
        gemini = create_client()
        app.state.gemini = gemini
        yield
    finally:
        if gemini:
            gemini.close()
        if driver:
            driver.close()


app = FastAPI(title="SkillGraph", lifespan=lifespan)
app.state.driver = None
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.middleware("http")
async def apply_request_policy(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if request.headers.get("sec-fetch-site") in {"cross-site", "same-site"} or (
            origin and urlsplit(origin).netloc.lower() != request.url.netloc.lower()
        ):
            return JSONResponse({"message": "Requests must come from the same origin."}, status_code=403)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-App-Version"] = APP_VERSION
    if request.url.path.startswith("/api/") or request.url.path in HOME_PAGES.values():
        response.headers["Cache-Control"] = "no-store"
    else:
        # Browsers must check for new styles and scripts; unchanged files still answer 304.
        response.headers["Cache-Control"] = "no-cache"
    return response


def answer_failure(request: Request, message: str, status: int, headers=None):
    """Send people who open a page to the sign-in page with a reason. API callers get JSON."""
    if request.url.path not in HOME_PAGES.values():
        return JSONResponse({"message": message}, status_code=status, headers=headers)
    reason = "unavailable" if status >= 500 else "expired" if auth.COOKIE_NAME in request.cookies else None
    return RedirectResponse("/login" + (f"?reason={reason}" if reason else ""), status_code=303)


@app.exception_handler(HTTPException)
async def handle_api_error(request: Request, exc: HTTPException):
    return answer_failure(request, exc.detail, exc.status_code, exc.headers)


@app.exception_handler(RequestValidationError)
async def handle_invalid_input(request: Request, exc: RequestValidationError):
    failure = exc.errors()[0]
    field = ".".join(str(part) for part in failure["loc"] if part not in {"body", "path", "query"})
    text = failure["msg"].removeprefix("Value error, ")
    message = f"{field}: {text}" if field else text
    return JSONResponse({"message": message}, status_code=422)


@app.exception_handler(Neo4jError)
@app.exception_handler(ServiceUnavailable)
@app.exception_handler(SessionExpired)
async def handle_database_error(request: Request, exc: Exception):
    logger.error("Neo4j request failed (%s)", type(exc).__name__)
    if isinstance(exc, (ServiceUnavailable, SessionExpired)) or getattr(exc, "is_retryable", lambda: False)():
        return answer_failure(request, "Database is temporarily unavailable.", 503)
    return answer_failure(request, "Database operation failed.", 500)


@app.get("/")
@app.get("/login")
def read_login():
    return FileResponse(TEMPLATES / "login.html")


def home_page(account, role, template):
    if account["role"] != role:
        return RedirectResponse(HOME_PAGES[account["role"]], status_code=303)
    return FileResponse(TEMPLATES / template)


@app.get("/employee")
def read_employee_dashboard(account=Depends(current_account)):
    return home_page(account, "Employee", "employee_index.html")


@app.get("/pm")
def read_pm_dashboard(account=Depends(current_account)):
    return home_page(account, "Project Manager", "pm_dashboard.html")


@app.get("/admin")
def read_admin_dashboard(account=Depends(current_account)):
    return home_page(account, "Admin", "admin.html")


@app.get("/{page}.html")
def read_old_page(page: str):
    if page not in OLD_PAGES:
        raise HTTPException(404, "Not Found")
    return RedirectResponse(OLD_PAGES[page], status_code=303)


@app.get("/health")
def health(driver=Depends(get_driver)):
    with driver.session(database=DATABASE) as session:
        session.run("RETURN 1").consume()
    return {"status": "ok"}



app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(profiles.employee_router)
app.include_router(profiles.pm_router)
app.include_router(certificates.employee_router)
app.include_router(certificates.pm_router)
app.include_router(projects.router)
app.include_router(tasks.router)


def run():
    import uvicorn

    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")))
