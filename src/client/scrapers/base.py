from abc import ABC, abstractmethod
import traceback

import requests
from shared.models import Manga
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse, Response

class ScraperBase(ABC):

    async def resolve_task(self, task: ScrapeMangaTask | ScrapePageTask) -> ScrapeMangaResponse | ScrapePageResponse:
        if isinstance(task, ScrapeMangaTask):
            try:
                return await self._scrape_manga(task)
            except Exception as e:
                print(f"Error scraping manga {task.manga.identifier} for site {task.site}: {e}")
                traceback.print_exc()
                return ScrapeMangaResponse(
                    task_id=task.task_id,
                    site=task.site,
                    manga=Manga(source_site=task.site,identifier=task.manga.identifier),
                    success=False
                )
        else:
            try:
                return await self._scrape_page(task)
            except Exception as e:
                print(f"Error scraping page {task.page} for site {task.site}: {e}")
                traceback.print_exc()
                return ScrapePageResponse(
                    task_id=task.task_id,
                    site=task.site,
                    pages=[],
                    page=task.page,                                     
                    success=False,
                    last=False
                )

    @abstractmethod
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        pass

    @abstractmethod
    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        pass