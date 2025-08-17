import asyncio
from dataclasses import asdict, dataclass, field
import json
import os
import uuid
from dacite import from_dict
from shared.tasks import ScrapeMangaResponse, ScrapeMangaTask, ScrapePageResponse, ScrapePageTask
from dashboard import send_message, send_update

@dataclass
class Site:
    name: str
    page: int = field(default=0)
    failed_pages: list[ScrapePageTask] = field(default_factory=list)
    total_pages: int = field(default_factory=int)
    tasks: list[ScrapeMangaTask] = field(default_factory=list)
    scraped_manga: int = field(default=0)
    page_finished: bool = field(default=False)
    finished: bool = field(default=False)

    async def received_response(self, data):
        if isinstance(data, ScrapePageResponse):
            await self._received_page(data)
        elif isinstance(data, ScrapeMangaResponse):
            await self._received_manga(data)

    async def _received_manga(self, res: ScrapeMangaResponse):
        from nodes.CentralNode import CentralNode
        if res.success:
            self.scraped_manga += 1
            await CentralNode.instance.saver.save_manga_async(res.manga)
        else:
            self.tasks.append(res.to_task())
            await send_message(self.name, f"Error for scraping manga {res.manga.identifier}; readding to queue", severity=2)

    async def _received_page(self, data: ScrapePageResponse):
        if data.success:
            if data.last:
                self.page = 1
                self.page_finished = True
            self.tasks.extend(data.get_page_tasks())
        else:
            await send_message(self.name, f"Error for scraping page {self.name}; retrying", severity=2)
            self.failed_pages.append(ScrapePageTask(f"p{uuid.uuid4()}", self.name, data.page))

    @property
    def _next_page(self):
        self.page += 1
        return ScrapePageTask(f"p{uuid.uuid4()}", self.name, self.page)        

    @property
    def next_task(self):
        if self.page_finished and len(self.tasks) == 1:
            self.finished = 1
        return (
            self.tasks.pop() if self.tasks else
            self.failed_pages.pop() if self.failed_pages else
            self._next_page
        )
    
    def to_dict(self):
        return {
            "name": self.name,
            "current_page": self.page,
            "total_pages": self.total_pages,
            "scraped_manga": self.scraped_manga,
            "queued_manga": len(self.tasks)
        }


class SiteDict(dict[str, Site]):
    def __getitem__(self, key):
        asyncio.get_running_loop().create_task(send_update(self))
        return super().__getitem__(key)

    def to_dict(self):
        return {
            key: asdict(value)
            for key, value in self.items()
        }
    
    @classmethod
    def from_dict(cls, dic: dict):
        return cls({
            key: from_dict(Site, value)
            for key, value in dic.items()
        })

    def __missing__(self, key):
        value = Site(key)
        self[key] = value
        return value

if os.path.isfile("./data/scrape_progress.json"):
    with open("./data/scrape_progress.json","r",encoding="utf-8") as f:
        SITES = SiteDict.from_dict(json.load(f))
else:
    SITES = SiteDict()