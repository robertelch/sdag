import asyncio
from dataclasses import asdict
import traceback
import msgpack
from dacite import from_dict
from websockets.asyncio.client import connect
from shared.com_utils import serialize_message, deserialize_message
from shared.tasks import ScrapeMangaResponse, ScrapeMangaTask, ScrapePageResponse, ScrapePageTask
from shared.handshake import Handshake
from scrapers.barrel import SCRAPERS
print(SCRAPERS)
TASK_MODELS = {
    "p": ScrapePageTask,
    "m": ScrapeMangaTask,
}

class CentralNode:
    def __init__(self, connection_uri: str):
        self.connection_uri = connection_uri
        self.websocket = None

    def resolve_message(self, task_bytes: bytes):
        data = deserialize_message(task_bytes)
        return data
    
    async def connect(self):
        self.websocket = await connect(self.connection_uri)
        await self.perform_handshake()

    async def perform_handshake(self):
        handshake = Handshake(list(SCRAPERS.keys()))

        await self.websocket.send(msgpack.packb(asdict(handshake), use_bin_type=True))
        try:
            ack = await asyncio.wait_for(self.websocket.recv(), timeout=10)
            try:
                ack_data = from_dict(Handshake, msgpack.unpackb(ack, raw=False))
                if ack_data != handshake:
                    raise RuntimeError("Handshake failed: invalid acknowledgment")
                print("Handshake successful.")
            except:
                raise RuntimeError("Handshake failed: invalid acknowledgment")
        except asyncio.TimeoutError:
            raise RuntimeError("Handshake failed: timeout waiting for acknowledgment")

    async def close(self):
        if self.websocket:
            await self.websocket.close()

    async def handle_message(self, message):
        task = await asyncio.to_thread(self.resolve_message,message)

        response: ScrapeMangaResponse | ScrapePageResponse = await SCRAPERS[task.site].resolve_task(task)

        await self.websocket.send(serialize_message(response))

    async def listen(self):
        await self.connect()
        print("Connected to Central Node.")
        try:
            async for message in self.websocket:
                asyncio.create_task(self.handle_message(message))
        except asyncio.CancelledError:
            print("Listener cancelled.")
        except Exception:
            print("Unexpected error:")
            traceback.print_exc()
        finally:
            await self.close()