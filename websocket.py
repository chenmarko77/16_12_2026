from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import List
from pathlib import Path
from fastapi.responses import FileResponse

app = FastAPI()

class ConnectionManager:
    def __init__(self):
        # Створює список вебсокетів на перед запуском сервера
        # В майбутньому будуть зберігатись зв'язки
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        # Приймає зв'язок, встановлює.
        await websocket.accept()
        # Додає зв'язок до списку зв'язків
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        # Умова перевіряє чи зв'язок активний, тоді розривається зв'язок
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            # Пробує надіслати повідомлення на сокет, який є в JS
            await websocket.send_text(message)
        except Exception:
            # Якщо помилка, видалення зв'язку зі списку
            self.disconnect(websocket)

    async def broadcast(self, message: str):
        disconnected = []
        # Перебирає всі зв'язки до кожного робить оновлення
        for connection in self.active_connections:
            try:
                # До кожного учасника групи, робить розсилку
                await connection.send_text(message)
                
                await connection.send_json()
            except Exception:
                # Якщо буде помилка прий сповіщенні клієнта, то його буде додано до списку
                disconnected.append(connection)
        # Тоді видаляє зв'язку зі списку, які не є робочими
        for conn in disconnected:
            self.disconnect(conn)

manager = ConnectionManager()

# /ws/123
# /ws/1234
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: int):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"Ви написали: {data}", websocket)
            await manager.broadcast(f"Клієнт #{client_id} каже: {data}")
    except WebSocketDisconnect:
        await manager.broadcast(f"Клієнт #{client_id} покинув чат")
    finally:
        manager.disconnect(websocket)
        
HTML_FILE = Path(__file__).parent / "templates" / "index.html"

@app.get("/", response_class=FileResponse)
async def home():
    return HTML_FILE