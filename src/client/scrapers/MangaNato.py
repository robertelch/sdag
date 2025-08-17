import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class MangaNato(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaNato")
        selector, _ = await initial.make_request_for_XRM(f"https://www.manganato.gg/manga-list/latest-manga?page={task.page}", "GET")
        
        identifiers = selector.descendants("div").filter(Filter.contains("class","list-truyen-item-wrap")).descendants("h3").nth_descendant("a", 1).get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 24
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://www.manganato.gg/manga/{manga.identifier}", "GET")
        
        info_box = selector.descendants("ul").filter(Filter.contains("class","manga-info-text"))

        manga.staff = info_box.nth_child("li",2)[0].descendants("a").text().as_list()
        manga.tags = info_box.children("li").filter(Filter.contains("class","genres")).descendants("a").text().as_list()
        name = info_box.nth_child("li",1).nth_child("h1",1).text().as_list()
        altname = [g.strip() for g in t[0].replace("Alternative :","").split(";")] if (t := info_box.nth_child("li",1).nth_child("h2",1).text().as_list()) else []
        manga.titles = name + altname

        chapter_divs = selector.descendants("div").filter(Filter.contains("class","chapter-list")).children("div").filter(Filter.contains("class","row"))
        chapter_a_tags = chapter_divs.nth_descendant("a",1)
        chapter_identifiers = chapter_a_tags.get_attribute("href").split_and_index("/",-1).as_list()
        chapter_numbers = [(match.group() if (match := re.search(r'\d+(?:\.\d+)?', s)) else None) for s in chapter_a_tags.text() ]
        
        chapter_times = chapter_divs.nth_child("span",3).get_attribute("title").as_list()

        manga.chapters = [Chapter(
            source_site="MangaNato",
            identifier=chapter_identifiers[i],
            title=None,
            chapter=chapter_numbers[i],
            volume=None,
            date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
            groups=None,
            language="en"
        ) for i in range(len(chapter_divs))]
        return task.response(manga=manga)
