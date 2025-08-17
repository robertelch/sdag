import re
import bs4
import dateparser

from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester

class MangaFire(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        page = MangaPageWithRequester(source_site="MangaFire", identifier=f"page_{task.page}")
        resp = await page.make_request(f"https://mangafire.to/added?page={task.page}", "GET")
        soup = bs4.BeautifulSoup(resp.text, features="lxml")

        ids = [el.select_one("a").get("href").split(".")[-1] for el in soup.select(".unit")]
        pages = [
            MangaPage(
                source_site="MangaFire",
                identifier=id,
            )
            for id in ids
        ]

        return task.response(
            pages=pages,
            last=not bool(pages)
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        manga = task.manga.to_manga()
        id = manga.identifier  
        
        resp = await manga.make_request(f"https://mangafire.to/manga/{id}", "GET")
        soup = bs4.BeautifulSoup(resp.text, features="lxml")

        page_element = soup.select_one("#manga-page")
        info_box = page_element.select_one(".main-inner .info")
        title = info_box.select_one("h1").get_text(strip=True)
        all_titles = [t.strip() for t in (info_box.select_one("h6").get_text().split(";") + [title])]

        lang_dropdown = page_element.select_one('[data-name="chapter"] .dropdown-menu')
        languages = [a.get("data-code") for a in lang_dropdown.select("a")]

        all_chapters = []
        for lang in languages:
            chapter_resp = await manga.make_request(
                f"https://mangafire.to/ajax/manga/{id}/chapter/{lang.lower()}", 
                "GET"
            )
            chapter_soup = bs4.BeautifulSoup(chapter_resp.json().get("result", ""), "html.parser")
            
            chaps = [
                Chapter(
                    source_site="MangaFire",
                    identifier="/".join(item.find("a")["href"].strip("/").split("/")[-2:]),
                    title=title_list[1]
                        if (
                            title_list := item.find("a")
                            .find_all("span")[0]
                            .get_text(strip=True)
                            .split(":")
                        )
                    else None,
                    chapter=match.group(1)
                        if (match := re.search(r"Chap\s*(\d+(?:\.\d+)?)", item.find("a")["title"]))
                        else None,
                    volume=match.group(1)
                        if (match := re.search(r"Vol\s*(\d+(?:\.\d+)?)", item.find("a")["title"]))
                        else None,
                    date=(
                        d.strftime("%Y-%m-%d")
                            if (
                                d := dateparser.parse(
                                    item.find("a").find_all("span")[1].get_text(strip=True)
                                )
                            )
                            else None
                    ),
                    groups=None,
                    language=lang.lower(),
                )
                for item in chapter_soup.select("li.item")
            ]

            all_chapters += chaps


        meta_info = page_element.select_one(".meta")

        manga.staff = [t.strip() for t in meta_info.find("span", string="Author:").parent.text.split(":")[1].split(",")]
        manga.tags = [t.strip() for t in meta_info.find("span", string="Genres:").parent.text.split(":")[1].split(",")]
        manga.chapters = all_chapters or None
        manga.titles = all_titles

        return task.response(
            manga=manga
        )
