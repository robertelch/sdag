import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class NovaManga(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="NovaManga")
        selector, _ = await initial.make_request_for_XRM(f"https://novamanga.com/search?&page={task.page-1}", "POST")
        
        identifiers = selector.descendants("img").filter(Filter.equals("loading","lazy")).parent().parent().get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 20
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, _ = await manga.make_request_for_XRM(f"https://novamanga.com/series/{manga.identifier}", "GET")
        
        manga.staff = []
        manga.tags = list(set(selector.descendants("p").filter(Filter.text_equals("Genre")).parent().descendants("button").text().strip().as_list()))
        manga.titles = selector.descendants("h1").text().as_list()

        chapter_items = selector.descendants("div").filter(Filter.exists("data-episodes")).children("a")

        chapter_numbers = [g.group() if (g := re.search(r'\d+(?:\.\d+)?', number_part)) else number_part for number_part in chapter_items.nth_descendant("p",1).text()]
        chapter_identifiers = chapter_items.get_attribute("href").split_and_index("/",-1)
        chapter_times = chapter_items.nth_descendant("p",2).text()
        manga.chapters = [Chapter(
                source_site="NovaManga",
                identifier=chapter_identifiers[i],
                title=None,
                chapter=chapter_numbers[i],
                volume=None,
                date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
                groups=None,
                language="en"
            ) for i in range(len(chapter_items))]
        return task.response(manga=manga)
