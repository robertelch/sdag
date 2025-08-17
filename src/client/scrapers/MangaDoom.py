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
pages = ['','/a', '/b', '/c', '/d', '/e', '/f', '/g', '/h', '/i', '/j', '/k', '/l', '/m', '/n', '/o', '/p', '/q', '/r', '/s', '/t', '/u', '/v', '/w', '/x', '/y', '/z']
class MangaDoom(ScraperBase):

    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaDoom")
        selector, _ = await initial.make_request_for_XRM(f"https://manga-doom.com/manga-directory{pages[task.page-1]}", "GET")
        
        identifiers = selector.descendants("a").filter(Filter.contains("class","manga-info-qtip")).get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=pages[task.page-1]=="/z"
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, _ = await manga.make_request_for_XRM(f"https://manga-doom.com/{manga.identifier}", "GET")


        titles = selector.descendants("h5").filter(Filter.contains("class","widget-heading"))[0].text().strip() + selector.descendants("dt").filter(Filter.text_contains("Alternative Name:")).following_siblings()[0].text().split(",").strip().clean()
        
        manga.titles = titles.as_list()


        manga.tags = selector.descendants("dt").filter(Filter.text_contains("Categories:")).following_siblings()[0].descendants("a").text().strip().as_list()
        manga.staff = selector.descendants("dt").filter(Filter.text_contains("Author:") | Filter.text_contains("Artist:")).following_siblings()[0].descendants("a").text().strip().as_list()

        chapter_tr = selector.descendants("ul").filter(Filter.contains("class","chapter-list")).children("li")

        chapter_identifiers = chapter_tr.nth_descendant("a",1).get_attribute("href").split_and_index("/",-1)
        chapter_raw_strings = chapter_tr.nth_descendant("a",1).nth_child("span",1).text()
        chapter_times = chapter_tr.nth_descendant("a",1).nth_child("span",2).text()


        batched_detected = get_ch_and_vol_batch(chapter_raw_strings, manga.titles)

        manga.chapters = [
            Chapter(
                source_site="MangaDoom",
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
