import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester

class MangaGo(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaGo")
        selector, _ = await initial.make_request_for_XRM(f"https://www.mangago.me/genre/All/{task.page}", "GET")
        
        identifiers = selector.descendants("img").filter(Filter.contains("class","showdesc")).get_attribute("_mid").as_list()

        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=identifiers[-1]=="kantai_collection_blue_sky_blue_doujinshi"
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://www.mangago.me/read-manga/{manga.identifier}", "GET", override_encoding="utf-8")
        chapters = selector.descendants("table").filter(Filter.contains("id","chapter_table") | Filter.contains("class","uk-table")).nth_child("tbody",1).children("tr")

        volume_pattern = re.compile(r"Vol\. ?(?P<volume>\d+(?:\.\d+)?)")
        chapter_pattern = re.compile(r"Ch\. ?(?P<chapter>\d+(?:\.\d+)?)")

        chaps: list[Chapter] = []
        for chap in chapters:
            chap_volume_text = chap.nth_descendant("a",1).text().as_list()[0]
            volume_match = volume_pattern.search(chap_volume_text)
            chapter_match = chapter_pattern.search(chap_volume_text)
            volume = volume_match.group("volume") if volume_match else None
            chapter = chapter_match.group("chapter") if chapter_match else None

            title = ti[1] if len((ti := chap_volume_text.split(":"))) > 1 else None
            identifier = chap.nth_descendant("a",1).get_attribute("href").split_and_index("/",-3).as_list()[0]
            date = dateparser.parse(chap.nth_child("td",3).text().as_list()[0]).strftime("%Y-%m-%d")
            chaps.append(
                Chapter(
                    source_site="MangaGo",
                    identifier=identifier,
                    title=title,
                    chapter=chapter,
                    volume=volume,
                    date=date,
                    groups=None,
                    language="en"
                )
            )

        manga.chapters = chaps
        manga.titles = (
            selector.descendants("div").filter(Filter.contains("class","w-title")).children("h1").text().as_list()
            + selector.descendants("*").filter(Filter.text_equals("Alternative:")).parent().text().as_list()[0].replace("Alternative:","").split(";")
            )
        manga.staff = selector.descendants("*").filter(Filter.text_equals("Author:")).parent().children("a").text().as_list() + selector.descendants("*").filter(Filter.text_equals("Author(s):")).parent().children("a").text().as_list()
        manga.tags = selector.descendants("*").filter(Filter.text_equals("Genre(s):")).parent().children("a").text().as_list()
        return task.response(manga=manga)
