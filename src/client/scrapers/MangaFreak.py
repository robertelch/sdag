import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
from util.extract import get_ch_and_vol_batch
import re
class MangaFreak(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaFreak")
        selector, _ = await initial.make_request_for_XRM(f"https://ww2.mangafreak.me/Mangalist/All/{task.page}", "GET")
        
        identifiers = selector.descendants("h3").nth_descendant("a", 1).get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 18
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, _ = await manga.make_request_for_XRM(f"https://ww2.mangafreak.me/Manga/{manga.identifier}", "GET")
        m_data = selector.descendants("div").filter(Filter.contains("class","manga_series_data"))
        author = m_data.children("div").filter(Filter.text_contains("Written By")).text().replace("Written By: ","").split(",").as_list()
        artist = m_data.children("div").filter(Filter.text_contains("Illustrated By")).text().replace("Illustrated By: ","").split(",").as_list()

        manga.staff = author + artist
        manga.tags = m_data.descendants("div").filter(Filter.contains("class","series_sub_genre_list")).descendants("a").text().strip().as_list()
        altnames = m_data.children("div").filter(Filter.text_contains("Alternative Title")).text().replace("Alternative Title: ","").split(",").as_list()
        manga.titles = m_data.descendants("h1").text().as_list() + altnames

        chapter_tr = selector.descendants("div").filter(Filter.contains("class","manga_series_list")).descendants("tbody").children("tr")

        chapter_identifiers = chapter_tr.nth_descendant("a",1).get_attribute("href").split_and_index("/",-1)
        chapter_raw_strings = chapter_tr.nth_descendant("a",1).text()
        chapter_times = chapter_tr.nth_descendant("td",2).text()


        batched_detected = get_ch_and_vol_batch(chapter_raw_strings, manga.titles)

        manga.chapters = [
            Chapter(
                source_site="MangaFreak",
                identifier=chapter_identifiers[i],
                title=batched_detected[i]["title"],
                chapter=batched_detected[i]["chapter"],
                volume=batched_detected[i]["volume"],
                date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
                groups=None,
                language="en"
            )
        for i in range(len(chapter_tr))]

        return task.response(manga=manga)
