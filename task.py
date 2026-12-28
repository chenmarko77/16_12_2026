from fastapi import FastAPI, Request, Response, Depends, Header, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
from datetime import datetime
import logging
import asyncio

app = FastAPI()

@app.middleware("http")
async def global_middleware(request: Request, call_next: Callable):
    start_time = datetime.now()
    response = await call_next(request) # запускається обробка відповіді
    end_time = datetime.now()
    print(f"Request processing time: {end_time - start_time}")
    return response

@app.middleware("http")
async def global_middleware_header(request: Request, call_next: Callable):
    # Перед обробкою запиту, перевірки чи є пароль
    # print(request.url) # http://127.0.0.1:8000/main
    # print(request.url.path) # /main
    # print(request.method) # GET
    # print(request.headers.get('user-agent')) # Mozilla/5.0
    # response = await call_next(request)
    # return response
    if request.url.path == "/login":
        response = await call_next(request)
        response.set_cookie(
            key="access_token",
            value="admin",
            httponly=True,
            samesite="lax",
            path="/",)
        return response
    else:
        token = request.cookies.get("access_token", "") 
        if token.lower() != "admin":
            return JSONResponse(status_code=status.HTTP_401_UNAUTHORIZED,
                                content={"detail": "Invalid or no Access-Token"})
        response = await call_next(request)
        return response

        
@app.get("/")
async def main1():
    return {"message": "hello"}

@app.get("/main")
async def main2():
    await asyncio.sleep(1)
    return {"message": "main"}

@app.get("/login")
async def main3():
    return {"message": "hello"}

