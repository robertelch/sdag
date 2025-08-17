import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class MangaFox(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaFox")
        selector, _ = await initial.make_request_for_XRM(f"https://m.fanfox.net/latest/?page={task.page}", "GET")
        
        identifiers = selector.descendants("div").filter(Filter.contains("class","post")).nth_descendant("a", 1).get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 30
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://m.fanfox.net/manga/{manga.identifier}", "GET")
        
        manga.staff = selector.descendants("p").filter(Filter.text_contains("Author(s): ")).descendants("a").text().as_list()
        manga.tags = selector.descendants("div").filter(Filter.contains("class","manga-genres")).descendants("a").text().as_list()
        manga.titles = selector.descendants("p").filter(Filter.contains("class","title")).text().as_list()
        chapters = []
        volume_divs = selector.descendants("div").filter(Filter.contains("class","manga-chapters")).children("dl")
        for vol_div in volume_divs:
            chtitle = vol_div.nth_child("dt",1)
            chlist = vol_div.nth_child("dd",1)
            vol_num = t.group() if (t := re.search(r'\d+(?:\.\d+)?', chtitle.nth_child("span",1).text()[0])) else None
            chapter_tuples = [(match.group("number"), match.group("title")) if (match := re.match(r"Ch\s+(?P<number>\d+(?:\.\d+)?)(?:\s+(?P<title>.+))?", g)) else (None, None) for g in chlist.descendants("a").own_text()]
            chapter_times = chlist.descendants("a").descendants("span").filter(Filter.equals("style","float: right")).text()
            chapter_identifiers = chlist.descendants("a").get_attribute("href").as_list()
            chap_identifiers = []
            for ci in chapter_identifiers:
                g = ci.split("/")
                if len(g) == 8:
                    chap_identifiers.append("/".join(g[-3:]))
                else:
                    chap_identifiers.append("/".join(g[-2:]))
            chapters += [
                Chapter(
                    source_site="MangaFox",
                    identifier=chap_identifiers[i],
                    title=chapter_tuples[i][1],
                    chapter=chapter_tuples[i][0],
                    volume=vol_num,
                    date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
                    groups=None,
                    language="en"
                )
            for i in range(len(chapter_identifiers))]
        manga.chapters = chapters
        return task.response(manga=manga)
