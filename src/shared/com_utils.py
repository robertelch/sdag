from dataclasses import asdict
from typing import Union

from dacite import from_dict
import msgpack
from shared.tasks import ResponseContainer, TaskContainer
from shared.models import Manga, MangaPage
from shared.tasks import ScrapeMangaResponse, ScrapePageResponse, ScrapeMangaTask, ScrapePageTask, Response

def serialize_message(message: Union[ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse]) -> bytes:
    if isinstance(message, Response):
        return msgpack.packb(asdict(ResponseContainer(message)), use_bin_type=True)
    else:
        return msgpack.packb(asdict(TaskContainer(message)), use_bin_type=True)
    
def deserialize_message(message: bytes):
    raw = msgpack.unpackb(message, raw=False)
    discriminated_type = raw["c_type"]
    if discriminated_type == "Task":
        return from_dict(TaskContainer, raw).message
    else:
        return from_dict(ResponseContainer, raw).message