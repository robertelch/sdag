import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class MangaPub(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaPub")
        selector, _ = await initial.make_request_for_XRM(f"https://mangapub.com/latest?page={task.page}", "GET")
        
        identifiers = selector.descendants("h3").nth_descendant("a", 1).get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 30
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        headers = {
            "Referer": "https://mangapub.com"
        }

        selector, _ = await manga.make_request_for_XRM(f"https://mangapub.com/manga/{manga.identifier}", "GET")
        bookId = re.search(r'bookId\s*=\s*"([^"]+)"', selector.descendants("div").filter(Filter.contains("class", "main-container")).nth_child("script",1).text()[0]).group(1)
        chapter_selector, _ = await manga.make_request_for_XRM(f"https://mangapub.com/api/book/{bookId}/chapters", "GET", headers=headers)
        
        manga.staff = selector.descendants("strong").filter(Filter.text_contains("Author(s):")).parent().descendants("span").text().as_list()
        manga.tags = selector.descendants("strong").filter(Filter.text_contains("Genre(s):")).parent().descendants("a").text().replace(",","").strip().as_list()
        altnames = selector.descendants("strong").filter(Filter.text_contains("Alternative")).parent().descendants("span").text().split(",").strip().as_list()
        manga.titles = selector.descendants("h1").text().as_list() + altnames

        chapter_numbers = chapter_selector.descendants("li").nth_descendant("strong",1).text().as_list()
        chapter_identifiers = chapter_selector.descendants("li").nth_descendant("a",1).get_attribute("href").split_and_index("/",-1)
        chapter_times = chapter_selector.descendants("time").text()
        chapters = []

        for i in range(len(chapter_numbers)):
            splits = chapter_numbers[i].split("-")
            number_part = splits[0]
            title = splits[1].strip() if len(splits) > 1 else None
            match = re.search(r'\d+(?:\.\d+)?', number_part)
            ch_num = match.group() if match else None
            if not ch_num and not title:
                title = chapter_numbers[i]
            date = dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d")
            chapters.append(Chapter(
                source_site="MangaPub",
                identifier=chapter_identifiers.as_list()[i],
                title=title,
                chapter=ch_num,
                volume=None,
                date=date,
                groups=None,
                language="en"
            ))
        manga.chapters = chapters
        return task.response(manga=manga)
