import asyncio
from playwright.async_api import async_playwright
import dateparser
from XRM.lxml import Filter, Selector
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class GodaComic(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="GodaComic")
        selector, _ = await initial.make_request_for_XRM(f"https://manhuascans.org/newss/page/{task.page}", "GET")
        
        identifiers = selector.descendants("h3").parent().parent().get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 18
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, _ = await manga.make_request_for_XRM(f"https://manhuascans.org/manga/{manga.identifier}", "GET")
        chapter_selector, _ = await manga.make_request_for_XRM(f"https://manhuascans.org/chapterlist/{manga.identifier}", "GET")

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            await page.goto(f"https://manhuascans.org/chapterlist/archmage-transcending-through-regression", wait_until="domcontentloaded")
            
            await asyncio.sleep(1)
            fin = await page.content()
            
            await browser.close()

        chapter_selector = Selector.from_html_string(fin)

        manga.staff = selector.descendants("div").filter(Filter.text_contains("Author:")).parent().descendants("a").text().as_list()
        manga.tags = selector.descendants("div").filter(Filter.contains("class","py-1"))[2].children("a").text().replace("#","").as_list()
        manga.titles = selector.descendants("h1").own_text().as_list()

        chapter_items = chapter_selector.descendants("div").filter(Filter.contains("class","chapteritem"))


        chapter_numbers = [match.group() if (match := re.search(r'\d+(?:\.\d+)?', title)) else None for title in chapter_items.nth_descendant("span",1).text()]
        chapter_identifiers = chapter_items.nth_descendant("a",1).get_attribute("href").split_and_index("/",-1)
        chapter_times = [dateparser.parse(time).strftime("%Y-%m-%d") for time in chapter_items.nth_descendant("span",2).text()]
        manga.chapters = [Chapter(
                        source_site="GodaComic",
                        identifier=chapter_identifiers[i],
                        title=None,
                        chapter=chapter_numbers[i],
                        volume=None,
                        date=chapter_times[i],
                        groups=None,
                        language="en"
                    ) for i in range(len(chapter_items))]
        return task.response(manga=manga)
