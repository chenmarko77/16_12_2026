from fastapi import FastAPI, Depends
import jwt
import time
from datetime import datetime, timezone, timedelta
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi import Form, Cookie, status, HTTPException
from fastapi.responses import RedirectResponse
from typing import Annotated

SECRET_KEY = "aj3eaihfsjbt4kgbdkb4tbd4krgbdtb4hfe4r4erkj"
TOKEN_AGE = 1

def create_access_token(user_id: int, username: str, password: str):
    expire = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_AGE)
    payload = {
        "user_id": user_id,
        "username": username,
        "password": password,
        "exp": expire
    }
    return jwt.encode(key=SECRET_KEY, payload=payload, algorithm="HS256")

def get_current_user(token: Annotated[str, Cookie(alias="access_token")] = None):
    if not token:
        raise HTTPException(
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
            headers={"Location": "/"},
        )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user_id = payload.get("user_id")
        username = payload.get("username")
        password = payload.get("password")
        if user_id is None or not username or not password:
            raise HTTPException(
                status_code=status.HTTP_307_TEMPORARY_REDIRECT,
                headers={"Location": "/"},
            )
        return {"user_id": user_id, "username": username, "password": password}
            
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
            headers={"Location": "/"},
        )



app = FastAPI()
templates = Jinja2Templates("templates")

@app.get("/")
def main_page(request: Request):
    return templates.TemplateResponse(request=request, name="main.html")

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    token = create_access_token(user_id=1, username=username, password=password)
    
    response = RedirectResponse(url="/profile", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="access_token", value=token, httponly=True, max_age=TOKEN_AGE * 60)
    return response

@app.get("/profile")
def profile(request: Request, current_user: Annotated[dict, Depends(get_current_user)]):
    return {"current_user": current_user["username"]}