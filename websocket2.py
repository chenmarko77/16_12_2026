from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import List
from pathlib import Path
from fastapi.responses import FileResponse
from datetime import datetime

app = FastAPI()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        await self.broadcast_user_count()

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            data = {"event": "chat_message",
                    "text": message}
            await websocket.send_json(data)
            # await websocket.send_text(message)
        except Exception:
            self.disconnect(websocket)

    async def broadcast(self, message: str, exclude: WebSocket | None = None):
        disconnected = []
        # Перебирає усі з'єднання і до кожного передає повідомлення користувача
        date = datetime.now().strftime("%d/%m/%Y, %H:%M:%S")
        data = {"event": "chat_message",
                "text": f"{message} | {date}",
                }
        for connection in self.active_connections:
            if connection is exclude:
                continue
            try:
                await connection.send_json(data)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)
            
    async def broadcast_user_count(self):
        count = len(self.active_connections)
        data = {
            "event": "user_count",
            "count": str(count)}
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(data)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)
        
    async def broadcast_user_typing(self, user, state):
        disconnected = []
        data = {
            "event": "user_typing",
            "user": user,
            "state": state
        }
        for conn in self.active_connections:
            try:
                await conn.send_json(data)
            except Exception:
                disconnected.append(conn)
        for conn in disconnected:
            self.disconnect(conn)
                
manager = ConnectionManager()

@app.websocket("/ws/{username}")
async def websocket_endpoint(websocket: WebSocket, username: str):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            event = data.get("event", "")
            if event == "send_message":
                message = data.get("text")
                await manager.broadcast(
                    f"{username} каже: {message}",
                    exclude=websocket,
                )
            elif event == "input_is_active":
                state = data.get("state", False)
                await manager.broadcast_user_typing(username, state)
            elif event == "send_greeting":
                await manager.broadcast(
                    f"{username} каже: Привіт!",
                    exclude=websocket,
                )
            
    except WebSocketDisconnect:
        await manager.broadcast(f"{username} покинув чат")
    finally:
        manager.disconnect(websocket)
        await manager.broadcast_user_typing(username, False)
        await manager.broadcast_user_count()
        
        
HTML_FILE = Path(__file__).parent / "templates" / "typing.html"
@app.get("/", response_class=FileResponse)
async def home():
    return HTML_FILE

"""
Завдання 2. Статуси повідомлень

Додати індикатор набору тексту та часові мітки для повідомлень.
Показувати "User X is typing..." коли хтось набирає повідомлення
Додати час відправлення до кожного повідомлення
Форматувати час залежно від дати (сьогодні, вчора, дата)
""" 