from abc import ABC, abstractmethod
import traceback
import yaml
import dateparser
import requests
from util.extract import get_ch_and_vol_batch
from shared.models import Chapter, InitialRequester, Manga, MangaWithRequester
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse, Response
from yaml_scrapers.parse_sxpath import execute_sxpath
from yaml_scrapers.SyamlDocument import SYAMLDocument
class YamlScraper():
    def __init__(self, scraper_path: str):
        self.syaml: SYAMLDocument = SYAMLDocument(scraper_path)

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


    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        data = self.syaml.formated(page=task.page)
        initial = InitialRequester(source_site=data["site"])
        selector, r = await initial.make_request_for_XRM(**data["page_request_kwargs"])

        identifiers = execute_sxpath(data["page_scrape"], selector)
        if data["site"] == "ReadManga":
            print(identifiers)            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < data["max_page_length"]
        )


    @abstractmethod
    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        data = self.syaml.formated(identifier=manga.identifier)

        selector, _ = await manga.make_request_for_XRM(**data["manga_request_kwargs"])


        if data.get("chapter_request_kwargs", ""): chapter_selector, _ = await manga.make_request_for_XRM(**data["chapter_request_kwargs"])
        else: chapter_selector = selector
        manga.tags = execute_sxpath(data["manga_tag"], selector) if data["manga_tag"] != "None" else []
        manga.staff = execute_sxpath(data["manga_staff"], selector) if data["manga_staff"] != "None" else []
        manga.titles = execute_sxpath(data["manga_title"], selector)

        chapter_tags = chapter_selector.xpath(data["chapter_tag_xpath"])
        chapter_identifiers = execute_sxpath(data["chapter_identifier"], chapter_tags)
        chapter_raw_strings = execute_sxpath(data["chapter_raw_string"], chapter_tags)
        chapter_times = execute_sxpath(data["chapter_time"], chapter_tags) if data["chapter_time"] != "None" else [None] * len(chapter_tags)

        chapter_languages = [lang] * len(chapter_tags) if len(lang := data["chapter_language"]) <= 5 else execute_sxpath(lang, chapter_tags)
        chapter_groups = execute_sxpath(group_sxpath, chapter_tags) if  (group_sxpath := data.get("chapter_group", "")) else [None] * len(chapter_tags)

        batched_detected = get_ch_and_vol_batch(chapter_raw_strings, manga.titles)

        manga.chapters = [
            Chapter(
                source_site=data["site"],
                identifier=chapter_identifiers[i],
                title=batched_detected[i]["title"],
                chapter=batched_detected[i]["chapter"],
                volume=batched_detected[i]["volume"],
                date=(t.strftime("%Y-%m-%d") if (t := dateparser.parse(time)) else None) if (time := chapter_times[i]) else None,
                groups=chapter_groups[i],
                language=chapter_languages[i]
            )
        for i in range(len(chapter_tags))]
        return task.response(manga=manga)
