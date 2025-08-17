import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester

class WeebCentral(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="WeebCentral")
        selector, _ = await initial.make_request_for_XRM(f"https://weebcentral.com/search/data?limit=32&offset={task.page * 32}&sort=Best+Match&order=Descending&official=Any&anime=Any&adult=Any&display_mode=Full+Display", "GET")
        
        identifiers = (
            selector.descendants("article")
            .filter(Filter.contains("class","bg-base-300")).nth_descendant("a", 1)
            .get_attribute("href").split_and_index("/", -2)
        )

        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 32
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://weebcentral.com/series/{manga.identifier}", "GET")
        chapter_selector, _ = await manga.make_request_for_XRM(f"https://weebcentral.com/series/{manga.identifier}/full-chapter-list", "GET")
        
        chapter_a_tags = chapter_selector.descendants("a").filter(Filter.contains("class", "flex"))
        chapter_a_text = chapter_a_tags.get_attribute("href").split_and_index("/",-1)
        chapter_text_names = chapter_a_tags.children("span").filter(Filter.contains("class","grow")).nth_descendant("span",1).text()

        chapters = []
        for (i, chapter_name) in enumerate(chapter_text_names):
            chapter_volume = (m := re.search(r'Volume\s+(\d+)', chapter_name)) and m.group(1)
            if m := re.search(r'(Chapter|Episode)\s+(\d+)', chapter_name):
                chapter_number = m.group(2)
                chapter_title = None
            else:
                chapter_title = chapter_name
                chapter_number = (m := re.search(r'(\d+)', chapter_name)) and m.group(1)
            chapters.append(Chapter(
                source_site="WeebCentral",
                identifier=chapter_a_text[i],
                title=chapter_title,
                chapter=chapter_number,
                volume=chapter_volume,
                date=dateparser.parse(chapter_a_tags[i].nth_descendant("time",1).get_attribute("datetime")[0]).strftime("%Y-%m-%d"),
                groups=None,
                language="en"
            ))
        strongs = selector.descendants("strong")
        manga.chapters = chapters
        manga.tags = strongs.filter(Filter.text_equals("Tags(s): ")).parent().descendants("a").text().as_list()
        manga.staff = strongs.filter(Filter.text_equals("Author(s): ")).parent().descendants("a").text().as_list()

        l = selector.descendants("strong").filter(Filter.text_contains("Associated Name(s)")).parent().text()
        mtitles = [
            line
            for r in l
            for line in r.replace("Associated Name(s)", "").splitlines()
            if line
        ]
        manga.titles = mtitles + selector.descendants("h1").filter(Filter.contains("class","text-2xl") & Filter.contains("class","font-bold")).text().as_list() 

        return task.response(manga=manga)
