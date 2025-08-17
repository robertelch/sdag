from dataclasses import dataclass
from abc import ABC
from typing import List, Literal, Union
import uuid
from shared.models import Manga, MangaPage


@dataclass
class Message(ABC):
    task_id: str
    site: str

@dataclass
class Task(Message):
    pass
    def __hash__(self):
        return hash(self.task_id)

@dataclass
class Response(Message):    
    pass

@dataclass
class ScrapePageTask(Task):
    page: int

    def response(self, pages: MangaPage, last: bool = False, success: bool = True):
        return ScrapePageResponse(
            task_id = self.task_id,
            site = self.site,
            pages=pages,
            page=self.page,
            success=success,
            last=last
        )

    def __hash__(self):
        return hash(self.task_id)

@dataclass
class ScrapeMangaTask(Task):
    manga: MangaPage

    def response(self, manga: Manga, success: bool = True):
        return ScrapeMangaResponse(
            task_id = self.task_id,
            site = self.site,
            manga=manga,
            success=success,
        )

    def __hash__(self):
        return hash(self.task_id)

@dataclass
class ScrapePageResponse(Response):
    pages: List[MangaPage]
    page: int
    success: bool = True
    last: bool = False

    def to_task(self):
        return ScrapePageTask(self.task_id, self.site, self.page)
    
    def get_page_tasks(self):
        return [ScrapeMangaTask(task_id=f"m{uuid.uuid4()}", site=self.site, manga=page) for page in self.pages]

    def __hash__(self):
        return hash((tuple(self.pages), self.last))

@dataclass
class ScrapeMangaResponse(Response):
    manga: Manga | None
    success: bool = True

    def to_task(self):
        return ScrapeMangaTask(self.task_id, self.site, MangaPage(self.site, self.manga.identifier))
    
@dataclass
class TaskContainer:
    message: Union[ScrapeMangaTask, ScrapePageTask]
    c_type: str = "Task"

@dataclass
class ResponseContainer:
    message: Union[ScrapePageResponse, ScrapeMangaResponse]
    c_type: str = "Response"
