import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
from util.extract import get_ch_and_vol_batch

headers = {
    "Origin": "https://mangahub.io",
}

class MangaHub(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaHub")


        payload = {
            "query": f"""
            {{
                search(
                    x: m01,
                    q: "",
                    genre: "all",
                    mod: ALPHABET,
                    count: true,
                    offset: {500 * task.page},
                    limit: 500
                ) {{
                    rows {{
                        slug
                    }}
                    count
                }}
            }}
            """
        }

        res = (await initial.make_request("https://api.mghcdn.com/graphql","POST", headers=headers, body=payload))
        print("THE TEXT IS")
        print(res.text)
        print("THE TEXT WAS")
        identifiers = [g["slug"] for g in res.json()["data"]["search"]["rows"]]

        return task.response(  
            pages=initial.to_manga_pages(identifiers),
            last=len(res.json()["data"]["search"]["rows"]) < 500
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        payload = {
            "query": """
                    {
                        manga(x: m01, slug: "kore-wa-koi-no-hanashi") {
                            title
                            author
                            artist
                            genres
                            alternativeTitle
                            chapters {
                                number
                                title
                                slug
                                date
                            }
                        }
                    }
                    """
        }
        res = (await manga.make_request("https://api.mghcdn.com/graphql","POST", headers=headers, body=payload))
        res = res.json()

        manga.staff = list(set(res["data"]["manga"]["author"].split(";") + res["data"]["manga"]["artist"].split(";")))
        manga.tags = res["data"]["manga"]["genres"].split(",")
        manga.titles = res["data"]["manga"]["alternativeTitle"].split(";") + [res["data"]["manga"]["title"]]
        batched = get_ch_and_vol_batch([ch["title"] for ch in res["data"]["manga"]["chapters"]], manga.titles)
        manga.chapters = [Chapter(
            source_site="MangaHub",
            identifier=f"chapter-{ch["number"]}",
            title=batched[i]["title"],
            chapter=str(ch["number"]),
            volume=batched[i]["volume"],
            date=dateparser.parse(ch["date"]).strftime("%Y-%m-%d"),
            groups=None,
            language="en"
        ) for i, ch in enumerate(res["data"]["manga"]["chapters"])]
        return task.response(manga=manga)
