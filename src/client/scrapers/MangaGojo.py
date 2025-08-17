import re
import bs4
import dateparser
from XRM import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
from util.extract import get_ch_and_vol_batch
import re
class MangaGojo(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaFreak")
        selector, _ = await initial.make_request_for_XRM(f"https://mangagojo.com/manga/?page={task.page}", "GET")
        
        identifiers = selector.descendants("div").filter(Filter.contains("class","bsx")).nth_child("a", 1).get_attribute("href").split_and_index("/", -2)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 30
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, _ = await manga.make_request_for_XRM(f"https://mangagojo.com/manga/{manga.identifier}", "GET")
        manga.tags = selector.descendants("a").filter(Filter.equals("rel","tag")).text().as_list()
        manga.staff = selector.xpath("//div[contains(@class, 'imptdt') and contains(., 'Author')]/i[1]").text().split(",").strip().as_list()
        manga.titles = selector.xpath("//h1[contains(@class, 'entry-title')]").text().as_list()

        chapter_tags = selector.xpath("//div[@id = 'chapterlist']//li[@data-num]")

        chapter_identifiers = chapter_tags.xpath("//a").get_attribute("href").split_and_index("/",-2)
        chapter_raw_strings = chapter_tags.xpath("//span[contains(@class, chapternum)]").text()
        chapter_times = chapter_tags.xpath("//span[contains(@class, chapterdate)]").text()


        batched_detected = get_ch_and_vol_batch(chapter_raw_strings, manga.titles)

        manga.chapters = [
            Chapter(
                source_site="MangaGojo",
                identifier=chapter_identifiers[i],
                title=batched_detected[i]["title"],
                chapter=batched_detected[i]["chapter"],
                volume=batched_detected[i]["volume"],
                date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
                groups=None,
                language="en"
            )
        for i in range(len(chapter_tags))]

        return task.response(manga=manga)
