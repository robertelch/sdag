import dateparser
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import InitialRequester, Chapter

class AtsuMaru(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        inreq = InitialRequester(source_site="AtsuMaru")
        res = await inreq.make_request(url=f"https://atsu.moe/collections/manga/documents/search?q=&page={task.page}&limit=250&query_by=title,englishTitle,otherNames&query_by_weights=3,2,1&include_fields=id,title,englishTitle,poster&num_typos=4,3,2", method="GET")
        data = res.json()["hits"]
        pages = inreq.to_manga_pages([manga["document"]["id"] for manga in data])

        return task.response(pages=pages, last=len(data) < 250)

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        manga = task.manga.to_manga()
        res = await manga.make_request(url=f"https://atsu.moe/api/manga/page?id={task.manga.identifier}", method="GET")
        resjon = res.json()
        comic_data = resjon["mangaPage"]

        manga.tags = [t["name"] for t in comic_data["tags"]]
        manga.staff = [t["name"] for t in comic_data["authors"]]
        manga.titles = [comic_data["title"]]
        manga.chapters = [
            Chapter(
                source_site="AtsuMaru",
                identifier=chapter['id'],
                title=None,
                chapter=str(chapter["number"]),
                volume=None,
                date=dateparser.parse(chapter["createdAt"]).strftime("%Y-%m-%d"),
                groups=None,
                language="en",
            ) 
        for chapter in comic_data["chapters"]]
        
        return task.response(manga=manga)