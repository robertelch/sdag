import json
import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re

def extract_chapters(text):
    def find_chapter_jsons(text):
        results = []
        start_pos = 0
        while True:
            # Find the next occurrence of '"chapter":{'
            idx = text.find('"chapter":{', start_pos)
            if idx == -1:
                break
            
            # Start scanning braces from the '{' after "chapter":
            brace_start = text.find('{', idx + len('"chapter":'))
            if brace_start == -1:
                break
            
            # Find the matching closing brace for this '{'
            depth = 0
            for i in range(brace_start, len(text)):
                if text[i] == '{':
                    depth += 1
                elif text[i] == '}':
                    depth -= 1
                    if depth == 0:

                        obj_start = text.rfind('{', 0, idx)
                        if obj_start == -1:
                            obj_start = idx
                        json_str = text[obj_start:i+1]
                        results.append(json_str)
                        start_pos = i+1
                        break
            else:
                break
        return results

    data = text.replace(r'\"', '"')
    data = text.replace(r'\\"', '"')

    chapter_jsons = find_chapter_jsons(data)

    results = []
    for js in chapter_jsons:
        try:
            js = js.replace("{\"chapter\":","")
            obj = json.loads(js)
            chapter = obj
            extracted = {
                "id": chapter.get("id") or None,
                "chap": chapter.get("chap") or None,
                "volume": chapter.get("volume") or None,
                "title": chapter.get("title") or None,
                "releaseTime": chapter.get("releaseTime"),
            }
            results.append(extracted)
        except:
            print(js)
            raise Exception("FUUUUUUUUU")

    return results

class CoffeeManga(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="CoffeeManga")
        selector, _ = await initial.make_request_for_XRM(f"https://coffeemanga.to/home?page={task.page}", "GET")
        
        identifiers = selector.descendants("img").filter(Filter.not_contains("class","hidden")).parent().parent().get_attribute("href").replace("/m","m")
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=len(identifiers) < 24
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()

        selector, res = await manga.make_request_for_XRM(f"https://coffeemanga.to/{manga.identifier}", "GET")

        manga.staff = selector.descendants("a").filter(Filter.contains("class","text-orange-600")).text().strip().as_list()
        manga.tags = []
        altnames = selector.descendants("h1").text().strip().as_list()
        manga.titles = selector.descendants("h1").following_siblings("div").descendants("p").text().strip().as_list() + altnames

        chapters = extract_chapters(res.text)
        
        manga.chapters = [
            Chapter(
                source_site="CoffeeManga",
                identifier=str(chapter["id"]),
                title=chapter["title"],
                chapter=chapter["chap"],
                volume=chapter["volume"],
                date=dateparser.parse(chapter["releaseTime"]).strftime("%Y-%m-%d"),
                groups=None,
                language="en"
            )
            for chapter in chapters
        ]

        return task.response(manga=manga)
