import asyncio
import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import Manga, MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
from util.extract import get_ch_and_vol_batch
import re
class Taadd(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="Taadd")
        selector, _ = await initial.make_request_for_XRM(f"http://my.taadd.com/search/es/?wd=&released=&author=&artist=&category_id=&out_category_id=&completed_series=&page={task.page}", "GET")
        
        identifiers = selector.descendants("h2").nth_descendant("a", 1).get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 30
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        desktop_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/115.0.0.0 Safari/537.36",
            "Viewport-Width": "1920",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
            "Connection": "keep-alive",
            # You can add more headers if needed to look more like a real desktop browser
        }

        selector, req = await manga.make_request_for_XRM(f"https://www.taadd.com/book/{manga.identifier}?waring=1", "GET", allow_redirect=False, headers=desktop_headers)

        main_title = selector.descendants("h1").filter(Filter.not_contains("class","main_bar")).text().as_list()

        if not main_title:
            print(req.text)
            raise Exception("Title not Found") 

        main_title = " ".join(main_title[0].split()[:-1]) if main_title else ""

        alt_titles = selector.descendants("h1").filter(Filter.not_contains("class","main_bar")).parent().following_siblings()[1].text().replace("Alternative:","").split(";").strip().clean()

        manga.titles = [main_title] + alt_titles.as_list()


        manga.staff = selector.descendants("td").filter(Filter.text_contains("Alternative:")).children("a").text().as_list()
        manga.tags = selector.descendants("h1").filter(Filter.not_contains("class","main_bar")).parent().following_siblings()[0].descendants("a").text().as_list()

        chapter_tr = selector.descendants("table").filter(Filter.equals("align","center")).descendants("tr").filter(Filter.equals("style","height:24px;background-color:#F3F3F3;"))

        chapter_identifiers = ["/".join(href.split("/"))[:-2] for href in chapter_tr.nth_descendant("a",1).get_attribute("href")]
        chapter_raw_strings = chapter_tr.nth_descendant("a",1).text()
        chapter_times = chapter_tr.nth_descendant("td",2).text()


        batched_detected = get_ch_and_vol_batch(chapter_raw_strings, manga.titles)

        manga.chapters = [
            Chapter(
                source_site="Taadd",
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
