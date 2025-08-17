import asyncio
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import json

active_connections = set()

async def send_update(update_data):
    json_safe_data = {
        site: {
            **{
                k: (list(v) if isinstance(v, set) else v)
                for k, v in stats.to_dict().items()
            }
        } for site, stats in update_data.items()
    }
    message = json.dumps({"message_type": "site_update", "content": json_safe_data})
    await broadcast_message(message)

async def send_message(site: str, message: str, severity: int):
    message = json.dumps({"message_type": "message", "site": site, "content": message, "severity": severity})
    await broadcast_message(message)

async def broadcast_message(message: str):
    disconnected = []
    for connection in active_connections:
        try:
            await connection.send_text(message)
        except Exception:
            disconnected.append(connection)
    for connection in disconnected:
        active_connections.remove(connection)
        
shutdown_event = asyncio.Event()

def launch_dashboard(central_node):
    app = FastAPI()

    @app.get("/")
    async def get_dashboard():
        with open("dashboard.html","r") as f:
            html = f.read()
        return HTMLResponse(html)

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        await websocket.accept()
        active_connections.add(websocket)
        try:
            while True:
                data = await websocket.receive_text()
        except Exception:
            pass
        finally:
            active_connections.remove(websocket)

    @app.post("/shutdown")
    async def shutdown():
        # Tell the main loop to exit
        shutdown_event.set()
        return {"status": "shutting down"}

    return app, shutdown_event