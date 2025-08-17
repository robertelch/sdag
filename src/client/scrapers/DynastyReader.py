import re
import dateparser
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import InitialRequester, Chapter




class DynastyReader(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        inreq = InitialRequester(source_site="DynastyReader")
        res = await inreq.make_request(url=f"https://dynasty-scans.com/series.json?page={task.page}", method="GET")
        data: dict = res.json()

        ids = [item["permalink"] for group in data.get("tags", []) for key in group for item in group[key]]

        return task.response(pages=inreq.to_manga_pages(ids), last=data["current_page"] == data["total_pages"])

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        manga = task.manga.to_manga()
        res = await manga.make_request(url=f"https://dynasty-scans.com/series/{task.manga.identifier}.json", method="GET")
        json_result = res.json()

        manga.tags = [t["name"] for t in json_result["tags"] if t["type"] == "General"]
        manga.staff = [t["name"] for t in json_result["tags"] if t["type"] == "Author"]
        manga.titles = [json_result["name"]] + json_result["aliases"]


        chapters = []
        current_volume = None
        for chapter in json_result["taggings"]:
            if (header := chapter.get("header","THERE")) != "THERE":
                match = re.search(r"Volume (\d+)", (header or ""))
                current_volume = match.group() if match else header
            else:
                match = re.match(r"Chapter (\d+(?:\.\d+)?)(?:: (.*))?$", chapter["title"])
                if match:
                    number = match.group(1)
                    title = match.group(2)  # group(2) could be None if no text after colon
                else:
                    number = None
                    title = chapter["title"]
                chapters.append(
                    Chapter(
                        source_site="DynastyReader",
                        identifier=chapter['permalink'],
                        title=title,
                        chapter=number,
                        volume=current_volume,
                        date=chapter["released_on"],
                        groups=[t["name"] for t in chapter["tags"] if t["type"] == "Scanlator"],
                        language="en",
                    )
                )
        manga.chapters = chapters
        return task.response(manga=manga)