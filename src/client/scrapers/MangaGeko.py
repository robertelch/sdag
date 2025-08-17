import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class MangaGeko(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaGeko")
        selector, _ = await initial.make_request_for_XRM(f"https://www.mgeko.cc/browse-comics/?genre_included=&genre_excluded=&tags_include=&tags_exclude=&minchaps=0&results={task.page}&filter=New", "GET")
        
        identifiers = selector.descendants("li").filter(Filter.contains("class","novel-item")).nth_descendant("a", 1).get_attribute("href").split_and_index("/", -2)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 30
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, _ = await manga.make_request_for_XRM(f"https://www.mgeko.cc/manga/{manga.identifier}", "GET")
        chapter_selector, _ = await manga.make_request_for_XRM(f"https://www.mgeko.cc/manga/{manga.identifier}/all-chapters", "GET")
        
        manga.staff = selector.descendants("span").filter(Filter.text_contains("Author")).parent().descendants("a").text().as_list()
        manga.tags = selector.descendants("strong").filter(Filter.text_contains("Categories")).parent().descendants("a").text().strip().as_list()
        altnames = selector.descendants("h2").filter(Filter.contains("class","alternative-title")).text().split("• ").strip().as_list()
        manga.titles = selector.descendants("h1").filter(Filter.contains("class","novel-title")).text().as_list() + altnames

        chapter_items = chapter_selector.descendants("li").filter(Filter.exists("data-chapterno"))



        chapter_numbers = chapter_items.nth_descendant("strong",1).text().split_and_index("-",0)
        chapter_identifiers = chapter_items.nth_descendant("a",1).get_attribute("href").split_and_index("/",-2)
        chapter_times = chapter_items.descendants("time").get_attribute("datetime")
        chapter_languages = chapter_items.nth_descendant("a",1).get_attribute("href").split_and_index("/",-3)
        manga.chapters = [Chapter(
                        source_site="MangaGeko",
                        identifier=chapter_identifiers[i],
                        title=None,
                        chapter=chapter_numbers[i],
                        volume=None,
                        date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
                        groups=None,
                        language=chapter_languages[i]
                    ) for i in range(len(chapter_items))]

        return task.response(manga=manga)
