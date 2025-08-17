import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import Chapter, MangaWithRequester, InitialRequester

class MangaBTT(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaBTT")
        selector, _ = await initial.make_request_for_XRM(f"https://manhwabtt.cc/find-story?sort=0&page={task.page}", "GET")
        
        identifiers = selector.descendants("h3").nth_descendant("a", 1).get_attribute("href").split_and_index("/", -1)
            
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 24
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://manhwabtt.cc/manga/{manga.identifier}", "GET")
        chapter_selector, _ = await manga.make_request_for_XRM(f"https://manhwabtt.cc/Story/ListChapterByStoryID", "POST", body={"StoryId":manga.identifier.split("-")[-1]}) 
        
        manga.tags = selector.descendants("a").filter(Filter.contains("class", "tr-theloai")).text().strip().as_list()
        manga.staff = []
        manga.titles = selector.descendants("h1").text().strip().as_list()

        chapter_divs = chapter_selector.descendants("div").filter(Filter.contains("class","chapter"))
        chapter_numbers = chapter_divs.text().replace("Chapter ", "")
        chapter_identifiers = [f"{a.split("/")[-2]}/{a.split("/")[-1]}" for a in chapter_divs.nth_child("a",1).get_attribute("href")]
        chapter_times = chapter_divs.following_siblings("div").filter(Filter.contains("class","col-xs-4")).text()
        manga.chapters = [
            Chapter(
                source_site="MangaBTT",
                identifier=chapter_identifiers[i],
                title=None,
                chapter=chapter_numbers[i],
                volume=None,
                date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
                groups=None,
                language="en"
            )
            for i in range(len(chapter_divs))
        ]

        return task.response(manga=manga)
