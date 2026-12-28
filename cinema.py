import os
import time
from pathlib import Path
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.templating import Jinja2Templates


SECRET_KEY = os.getenv("JWT_SECRET_KEY", "local-cinema-ticket-secret-change-me")
TOKEN_LIFETIME_SECONDS = 120
SUPPORTED_GENRES = {"action", "comedy"}
MOVIE_RECOMMENDATIONS = {
    "action": "Рекомендуємо подивитися: 'Месники'",
    "comedy": "Рекомендуємо подивитися: 'Сам удома'",
}

app = FastAPI(title="Цифрова каса кінотеатру")
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parent / "templates")
)
bearer_scheme = HTTPBearer(auto_error=False)


@app.get("/", response_class=HTMLResponse)
def cinema_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="cinema.html",
    )


@app.post("/get-ticket")
def get_ticket(
    username: Annotated[str, Form()],
    genre: Annotated[str, Form()],
):
    if genre not in SUPPORTED_GENRES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported genre",
        )

    token = jwt.encode(
        {
            "username": username,
            "genre": genre,
            "exp": time.time() + TOKEN_LIFETIME_SECONDS,
        },
        SECRET_KEY,
        algorithm="HS256",
    )
    return {"access_token": token, "token_type": "bearer"}


@app.get("/my-movie")
def my_movie(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=["HS256"],
        )
    except jwt.InvalidTokenError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    username = payload.get("username")
    genre = payload.get("genre")
    if not isinstance(username, str) or genre not in MOVIE_RECOMMENDATIONS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "username": username,
        "recommendation": MOVIE_RECOMMENDATIONS[genre],
    }
