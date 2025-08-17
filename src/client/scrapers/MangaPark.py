import re
import bs4
import dateparser
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
from XRM.lxml import Filter
from util.extract import get_ch_and_vol
language_resolver = {
    "German": "de",
    "English": "en"
}


class MangaPark(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        page = InitialRequester(source_site="MangaPark")
        selector, _ = await page.make_request_for_XRM(f"https://mangapark.net/search?page={task.page}", "GET")

        ids = selector.descendants("img").filter(Filter.contains_all("class", ["w-full", "rounded"])).parent().get_attribute("href").split_and_index("/", -1).split_and_index("-", 0)
        pages = page.to_manga_pages(ids)

        return task.response(pages=pages, last=not bool(pages))

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        manga: MangaWithRequester = task.manga.to_manga()
        
        # Get main manga page
        resp = await manga.make_request(f"https://mangapark.net/title/{manga.identifier}", "GET")
        soup = bs4.BeautifulSoup(resp.text, features="lxml")

        meta_info = soup.select_one('div.mt-3.md\\:mt-0.md\\:pl-3.grow.grid.gap-3.grid-cols-1.lg\\:grid-cols-3')

        children = list(meta_info.children)

        title_and_author_div: bs4.Tag = children[0]
        tags_and_more_div: bs4.Tag = children[1]

        def keep_only_ascii(text):
            return ''.join(char for char in text if ord(char) < 128)

        language_div = tags_and_more_div.select_one("div.whitespace-nowrap.overflow-hidden")


        chapter_div = soup.select_one("div.group.flex.flex-col")
        all_chapters = []
        chapters = chapter_div.select("div.px-2.py-2.flex.flex-wrap.justify-between")
        
        for chapter in chapters:
            cont = get_ch_and_vol(chapter.select_one("div.space-x-1").text, manga.titles)
            
            chap_time = dateparser.parse(chapter.select_one("time").text).strftime("%Y-%m-%d")
            a = chapter.select_one("a")["href"].split("/")[-1].split("-")[0]
            chap = Chapter(
                source_site="MangaPark",
                identifier=a,
                title=cont["title"],
                chapter=cont["chapter"],
                volume=cont["volume"],
                date=chap_time,
                groups=None,
                language=language_resolver.get(keep_only_ascii(language_div.text).split("Tr From")[0],"en")
            )
            all_chapters.append(chap)
        
        manga.chapters = all_chapters
        manga.titles = [title_and_author_div.select_one("h3.text-lg.md\\:text-2xl.font-bold").text]
        extra_titles_div = title_and_author_div.select_one("div.mt-1")
        manga.titles += (extra_titles_div.text.split("/") if extra_titles_div else [])
        author_div = title_and_author_div.select_one("div.mt-2")
        manga.staff = author_div.text.split("/") if author_div else []
        tags_div = tags_and_more_div.select_one("div.flex.items-center.flex-wrap")
        manga.tags = [tag.strip() for tag in tags_div.text.replace("Genres:","").split(",")] if tags_div else []

        return task.response(manga=manga)