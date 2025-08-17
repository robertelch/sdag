import dateparser
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import InitialRequester, Chapter

class NineKon(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        inreq = InitialRequester(source_site="NineKon")
        res = await inreq.make_request(url=f"https://api.ninekon.com/1.0/books?sort=dt&page={task.page}", method="GET",headers={"Referer": "https://app.ninekon.com/"})
        data = res.json()["books"]
        pages = inreq.to_manga_pages([manga["gid"] for manga in data])

        return task.response(pages=pages, last=len(data) < 72)

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        manga = task.manga.to_manga()
        res = await manga.make_request(url=f"https://api.ninekon.com/1.0/books/{task.manga.identifier}", method="GET",headers={"Referer": "https://app.ninekon.com/"})
        resjon = res.json()

        manga.tags = [a.strip() for a in resjon["tags"].split("|") if a]
        manga.staff = [str(resjon["author"]).strip()]
        manga.titles = [a.strip() for a in [resjon["title"]] + resjon["alternate"].split(";")]
        lang = resjon["lang"]
        manga.chapters = [
            Chapter(
                source_site="NineKon",
                identifier=chapter['gid'],
                title=None,
                chapter=str(chapter["ordinal"]),
                volume=None,
                date=None,
                groups=None,
                language=lang
            ) 
        for chapter in resjon["chapters"]]
        
        return task.response(manga=manga)