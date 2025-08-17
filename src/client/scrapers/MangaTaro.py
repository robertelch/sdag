import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class MangaTaro(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaTaro")
        body = {"page":task.page,"search":"","years":"[]","genres":"[]","types":"[]","statuses":"[]","sort":"post_desc","genreMatchMode":"any"}
        res = await initial.make_request(f"https://mangataro.net/wp-json/manga/v1/load", "POST",body=body)
        
        identifiers = [g["url"].split("/")[-1] for g in res.json()]
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 12
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://mangataro.net/manga/{manga.identifier}", "GET")
        
        manga.staff = selector.descendants("div").filter(Filter.text_contains("Author & Artist")).preceding_siblings("div").text().split(",").as_list()
        manga.tags = selector.descendants("a").filter(Filter.contains("class","bg-neutral-800/80")).parent().descendants("a").text().strip().as_list()
        alts = selector.nth_descendant("p",11).text().split("/").strip().as_list()
        manga.titles = selector.nth_descendant("h1",1).text().as_list() + alts

        chapter_divs = selector.descendants("a").filter(Filter.contains_all("class",["group", "flex", "items-center", "px-3", "md:px-4", "py-3", "hover:bg-neutral-700/30", "border-b", "border-neutral-700/30", "last:border-b-0", "transition-colors", "duration-150"]))
        chapter_identifiers = chapter_divs.get_attribute("href").split_and_index("/", -1)
        chapter_numbers = chapter_divs.nth_child("*",1).text().re_search(r'\d+(?:\.\d+)?')
        chapter_titles = chapter_divs.nth_child("*",2).text().strip().replace("N/A","")
        chapter_times = chapter_divs.nth_child("*",3).text().strip()

        manga.chapters = [
            Chapter(
                source_site="MangaTaro",
                identifier=chapter_identifiers[i],
                title=chapter_titles[i],
                chapter=chapter_numbers[i],
                volume=None,
                date=t.strftime("%Y-%m-%d") if (t := dateparser.parse(chapter_times[i])) else None,
                groups=None,
                language="en"
            )
        for i in range(len(chapter_divs))]

        return task.response(manga=manga)