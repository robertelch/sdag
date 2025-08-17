import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
def safeparse(dstr):
    return t.strftime("%Y-%m-%d") if (t := dateparser.parse(dstr)) else None

class MangaTown(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaTown")
        selector, _ = await initial.make_request_for_XRM(f"https://www.mangatown.com/directory/{task.page}.htm?name.az", "GET")
        
        identifiers = selector.descendants("p").filter(Filter.contains("class","title")).nth_descendant("a", 1).get_attribute("href").split_and_index("/", -2)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 30
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, g = await manga.make_request_for_XRM(f"https://www.mangatown.com/manga/{manga.identifier}", "GET")

        manga.staff = list(set(selector.descendants("b").filter(Filter.text_contains("Author(s):")).parent().descendants("a").text().strip().as_list() + selector.descendants("b").filter(Filter.text_contains("Artist(s):")).parent().descendants("a").text().strip().as_list()))
        manga.tags = selector.descendants("b").filter(Filter.text_contains("Genre(s):")).parent().descendants("a").text().strip().as_list()
        altnames = selector.descendants("strong").filter(Filter.text_contains("Alternative")).parent().own_text().split(";").strip().as_list()
        manga.titles = selector.descendants("h1").text().as_list() + altnames

        no_chapters = selector.descendants("div").filter(Filter.text_contains("No Manga Chapter"))
        if no_chapters:
            manga.chapters = []
            return task.response(manga=manga)
        chapter_items = selector.descendants("ul").filter(Filter.contains("class","chapter_list")).children("li")

        chapter_numbers = [match.group() if ((match := re.search(r'\d+(?:\.\d+)?', number_part))) else number_part for number_part in chapter_items.nth_child("a",1).text()]
        chapter_volumes = [match.group() if ((match := re.search(r'\d+(?:\.\d+)?', number_part)) and "Vol" in number_part) else None for number_part in chapter_items.nth_child("span",1).text()]
        chapter_titles = [g[0] if (not bool(re.search(r'\d{2},\d{4}', (g[0] if (g := number_part.nth_child("span",2).text()) else "11,1111"))) and not number_part == "new") else None for number_part in chapter_items]

        chapter_times = [safeparse(number_part) for number_part in chapter_items.children("span").filter(Filter.contains("class","time")).text()]
        chapter_identifiers = [
            "/".join(h.strip("/").split("/")[2:])
            for h in chapter_items.nth_child("a",1).get_attribute("href")
        ]  

        manga.chapters = [
            Chapter(
                source_site="MangaTown",
                identifier=chapter_identifiers[i],
                title=chapter_titles[i],
                chapter=chapter_numbers[i],
                volume=chapter_volumes[i],
                date=chapter_times[i],
                groups=None,
                language="en"
            )
        for i in range(len(chapter_items))]

        return task.response(manga=manga)
