
import hashlib
import os
import secrets
from threading import Lock
from time import monotonic
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pwdlib import PasswordHash
from pydantic import BaseModel, StringConstraints

from skillgraph.config import DATABASE

COOKIE_NAME = "skillgraph_session"
SESSION_HOURS = 8
PASSWORDS = PasswordHash.recommended()
DUMMY_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))

LOGIN_LIMIT = 5
LOGIN_WINDOW = 15 * 60
# shortcut: attempts are kept per process, move them to Neo4j before running several workers.
LOGIN_ATTEMPTS = {}
LOGIN_LOCK = Lock()

router = APIRouter(prefix="/api/v1")


class LoginRequest(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=254)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=256)]


def get_driver(request: Request):
    driver = request.app.state.driver
    if driver is None:
        raise HTTPException(503, "Database is not configured.")
    return driver


Driver = Annotated[object, Depends(get_driver)]


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_account(request: Request):
    token = request.cookies.get(COOKIE_NAME, "")
    if len(token) != 43:
        raise HTTPException(401, "Please sign in.")

    with get_driver(request).session(database=DATABASE) as session:
        account = session.run(
            """
            MATCH (s:AuthSession {tokenHash: $token})<-[:HAS_SESSION]-(a:Account)
            WHERE s.expiresAt > datetime()
            OPTIONAL MATCH (a)-[:FOR_EMPLOYEE]->(p:Person)
            WITH a, p WHERE a.role = 'Project Manager' OR (a.role = 'Employee' AND p IS NOT NULL)
            RETURN coalesce(p.personId, a.email) AS personId,
                   coalesce(p.personName, a.displayName) AS personName, a.role AS role
            """,
            token=token_hash(token),
        ).single()
    if not account:
        raise HTTPException(401, "Please sign in.")
    return account.data()


def require_pm(account=Depends(current_account)):
    if account["role"] != "Project Manager":
        raise HTTPException(403, "A project manager account is required.")
    return account


def require_employee(account=Depends(current_account)):
    if account["role"] != "Employee":
        raise HTTPException(403, "An employee account is required.")
    return account


def require_profile_access(employee_id: str, account=Depends(current_account)):
    if account["role"] != "Project Manager" and account["personId"] != employee_id:
        raise HTTPException(403, "You cannot access this employee profile.")


def count_login_attempt(key):
    now = monotonic()
    with LOGIN_LOCK:
        for old in [item for item, (_, expires) in LOGIN_ATTEMPTS.items() if expires <= now]:
            del LOGIN_ATTEMPTS[old]
        count, expires = LOGIN_ATTEMPTS.get(key, (0, now + LOGIN_WINDOW))
        if count >= LOGIN_LIMIT:
            wait = int(expires - now) + 1
            raise HTTPException(
                429, f"Too many failed sign-in attempts. Try again in {-(-wait // 60)} minutes.",
                headers={"Retry-After": str(wait)},
            )
        LOGIN_ATTEMPTS[key] = (count + 1, expires)


@router.post("/login")
def login(data: LoginRequest, request: Request, response: Response, driver=Depends(get_driver)):
    email = data.email.casefold()
    with driver.session(database=DATABASE) as session:
        account = session.run(
            """
            MATCH (a:Account {email: $email})
            OPTIONAL MATCH (a)-[:FOR_EMPLOYEE]->(p:Person)
            WITH a, p WHERE a.role = 'Project Manager' OR (a.role = 'Employee' AND p IS NOT NULL)
            RETURN a.passwordHash AS passwordHash, a.role AS role,
                   coalesce(p.personId, a.email) AS personId,
                   coalesce(p.personName, a.displayName) AS personName,
                   p IS NOT NULL AS hasProfile
            """,
            email=email,
        ).single()
        # Count before the slow password check so that parallel guesses cannot pass the limit.
        attempt = (email, request.client.host if request.client else "")
        count_login_attempt(attempt)
        password_hash = account["passwordHash"] if account else DUMMY_HASH
        valid = PASSWORDS.verify(data.password, password_hash)
        if not valid or not account or (account["role"] == "Employee" and not account["hasProfile"]):
            raise HTTPException(401, "Invalid email or password.")
        with LOGIN_LOCK:
            LOGIN_ATTEMPTS.pop(attempt, None)

        token = secrets.token_urlsafe(32)
        previous_token = request.cookies.get(COOKIE_NAME, "")
        created = session.run(
            """
            MATCH (a:Account {email: $email})
            SET a.sessionLock = true
            REMOVE a.sessionLock
            WITH a WHERE a.passwordHash = $passwordHash
            OPTIONAL MATCH (a)-[:HAS_SESSION]->(old:AuthSession)
            WHERE old.expiresAt <= datetime() OR old.tokenHash = $previous
            WITH a, collect(old) AS expired
            FOREACH (s IN expired | DETACH DELETE s)
            CREATE (a)-[:HAS_SESSION]->(:AuthSession {
                tokenHash: $token, expiresAt: datetime() + duration({hours: $hours})
            })
            RETURN a.email AS email
            """,
            email=email,
            passwordHash=password_hash,
            previous=token_hash(previous_token),
            token=token_hash(token),
            hours=SESSION_HOURS,
        ).single()
        if not created:
            raise HTTPException(401, "Sign-in details changed. Please try again.")

    response.set_cookie(
        COOKIE_NAME, token, max_age=SESSION_HOURS * 3600, httponly=True,
        samesite="strict", secure=os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
    )
    return {key: account[key] for key in ("personId", "personName", "role")}


@router.get("/session")
def read_session(account=Depends(current_account)):
    return account


@router.post("/logout", status_code=204)
def logout(request: Request):
    token = request.cookies.get(COOKIE_NAME, "")
    if len(token) == 43:
        with get_driver(request).session(database=DATABASE) as session:
            session.run(
                "MATCH (s:AuthSession {tokenHash: $token}) DETACH DELETE s",
                token=token_hash(token),
            ).consume()
    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME)
    return response
