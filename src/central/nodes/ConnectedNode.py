import asyncio
from dataclasses import asdict
from dacite import from_dict
import msgpack
from websockets.asyncio.server import ServerConnection
from shared.handshake import Handshake
from shared.tasks import ScrapeMangaTask, ScrapePageTask, Task
from dashboard import send_message
import traceback
from shared.com_utils import serialize_message, deserialize_message
from Sites import SITES

class ConnectedNode:
    def __init__(self, node: ServerConnection):
        self.node = node
        self.tasks_in_progress: dict[str, Task] = {}

    def handle_disconnection(self):
        print(f"Node {self.node.remote_address} closed connection.")
        for task in self.tasks_in_progress.values():
            if isinstance(task, ScrapePageTask):
                SITES[task.site].failed_pages.append(task.page)
            elif isinstance(task, ScrapeMangaTask):
                SITES[task.site].tasks.append(task)
        self.tasks_in_progress.clear()

    async def send_next_task(self, site: str):
        task = SITES[site].next_task
        await self.send_task(task)
        await send_message(
            task.site,
            f"Sent manga task for manga {task.manga.identifier} to node: {self.node.remote_address}"
            if task.task_id[0] == "m"
            else f"Sent page task for page {task.page} to node: {self.node.remote_address}",
            severity=0,
        )

    async def send_task(self, task: Task):
        self.tasks_in_progress[task.task_id] = task
        message = serialize_message(task)
        await self.node.send(message)

    async def execute_handshake(self):
        handshake_raw = await asyncio.wait_for(self.node.recv(), timeout=15)
        handshake = from_dict(Handshake, msgpack.unpackb(handshake_raw, raw=False))
        await self.node.send(msgpack.packb(asdict(handshake), use_bin_type=True))
        return handshake.supported_sites

    async def listen_for_messages(self):
        try:
            self.supported_site_list = await self.execute_handshake()
            await asyncio.gather(*(self.send_next_task(site) for site in self.supported_site_list))
            async for message in self.node:
                try:
                    data = deserialize_message(message)
                    del self.tasks_in_progress[data.task_id]
                    await SITES[data.site].received_response(data)
                    if not SITES[data.site].finished:
                        await self.send_next_task(data.site)
                except msgpack.ExtraData as e:
                    self.handle_disconnection()
                    print(f"[{self.node.remote_address}] Invalid msgpack data:", e)
                    
        except asyncio.TimeoutError:
            print(f"[{self.node.remote_address}] Handshake timeout – closing connection.")
            self.handle_disconnection()
            await self.node.close()
        except Exception as e:
            print(f"[{self.node.remote_address}] Error during handshake or message handling: {e}")
            traceback.print_exc()
            self.handle_disconnection()
            await self.node.close()

    def __hash__(self):
        return hash(self.node)
