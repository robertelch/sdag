import asyncio
import json
import os
from websockets.asyncio.server import serve, ServerConnection
from websockets.exceptions import ConnectionClosed
from nodes.ConnectedNode import ConnectedNode
from Sites import SITES
from database.main import MangaSaver

class CentralNode:

    instance: 'CentralNode' = None

    def __init__(self, host="0.0.0.0", port=8765):
        self.host = host
        self.port = port
        self.connected: list[ConnectedNode] = []
        self.stop_event = asyncio.Event()
        self.saver = MangaSaver(flush_interval=10)
        CentralNode.instance = self

    async def handler(self, websocket: ServerConnection):
        node = ConnectedNode(websocket)
        self.connected.append(node)
        try:
            await node.listen_for_messages()
        except ConnectionClosed:
            print(f"Connection closed: {websocket.remote_address}")
        finally:
            node.handle_disconnection()
            self.connected.remove(node)
            await websocket.close()

    async def start(self):
        print(os.path.isfile("./data/scrape_progress.json"))

        async with serve(self.handler, self.host, self.port):
            print(f"Server started on {self.host}:{self.port}. Press Ctrl+C to stop.")
            await self.stop_event.wait()

        print("Closing connections...")
        for node in self.connected:
            node.handle_disconnection()
        print("PROGSA")

        with open("./data/scrape_progress.json","w",encoding="utf-8") as f:
            json.dump(SITES.to_dict(), f, indent=4, ensure_ascii=False)
        print(os.path.isfile("./data/scrape_progress.json"))
    def stop(self):
        self.stop_event.set()