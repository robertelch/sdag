import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class ZinManga(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="ZinManga")
        selector, _ = await initial.make_request_for_XRM(f"https://www.zinmanga.net/manga/page/{task.page}?m_orderby=latest", "GET")
        
        identifiers = selector.descendants("img").filter(Filter.equals("width","110")).parent().get_attribute("href").split_and_index("/",-1).as_list()
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 12
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://www.zinmanga.net/manga/{manga.identifier}", "GET")


        manga.staff = []
        manga.tags = selector.descendants("h5").filter(Filter.text_contains("Genre(s)")).parent().parent().descendants("a").text().strip().as_list()
        alt_names = selector.descendants("h5").filter(Filter.text_contains("Alternative")).parent().parent().text().replace("Alternative","").strip().split(";").split("/").clean()
        manga.titles = (selector.descendants("div").filter(Filter.contains("class","post-title")).nth_child("h1",1).text().strip() + alt_names).as_list()

        chapter_lis = selector.descendants("div").filter(Filter.contains("class","chapter-list")).children("div").filter(Filter.contains("class","wp-manga-chapter"))
        chapter_numbers = [re.search(r'\d+(?:\.\d+)?', text).group() for text in chapter_lis.nth_descendant("a",1).text()]
        chapter_identifiers = chapter_lis.nth_descendant("a",1).get_attribute("href").split_and_index("/",-1)
        chapter_times = chapter_lis.descendants("span").filter(Filter.contains("class","chapter-release-date"))
        ch_times = []
        for time in chapter_times:
            if ct := time.descendants("i"):
                ch_times.append(ct.text()[0])
            else:
                ch_times.append(time.descendants("a").filter(Filter.contains("class","c-new-tag")).get_attribute("title").as_list()[0])
        ch_times = [dateparser.parse(g).strftime("%Y-%m-%d") for g in ch_times]
        
        manga.chapters = [Chapter(
                source_site="ZinManga",
                identifier=chapter_identifiers[i],
                title=None,
                chapter=chapter_numbers[i],
                volume=None,
                date=ch_times[i],
                groups=None,
                language="en"
            ) for i in range(len(chapter_lis))]

        return task.response(manga=manga)
