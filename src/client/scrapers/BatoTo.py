import bs4
import dateparser
import re
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import InitialRequester, MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester

class BatoTo(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        payload = {
            "query": """
                query GetSearchPage($select: Comic_Browse_Select) {
                    get_comic_browse(select: $select) {
                        items {
                            data {
                                id
                                slug
                            }
                        }
                    }
                }
            """,
            "variables": {
                "select": {
                    "page": task.page,
                    "size": 200
                }
            },
            "operationName": "GetSearchPage"
        }
        inreq = InitialRequester(source_site="BatoTo")
        res = await inreq.make_request(url="https://bato.to/ap2/", method="POST", body=payload)
        data = res.json()["data"]["get_comic_browse"]["items"]
        pages = inreq.to_manga_pages([f"{manga['data']['id']}||{manga['data']['slug']}" for manga in data])

        if data:
            return task.response(pages=pages)
        else:
            return task.response(pages=[], last=True)
        

    
    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        payload = {
            "query": """
                query GetManga($comicId: ID, $getComicNodeId: ID!) {
                    get_pub_chapterList(comicId: $comicId) {
                        id
                        data {
                            srcName
                            volume
                            serial
                            datePublic
                            title
                            groupNodes {
                                data {
                                    name
                                }
                            }
                        }
                    }
                    get_comicNode(id: $getComicNodeId) {
                        data {
                            tranLang
                            altNames
                            artists
                            authors
                            genres
                            origLang
                            originalPubFrom
                            originalPubTill
                            originalStatus
                            publishers
                            urlCoverOri
                            extraInfo
                            summary
                            name
                        }
                    }
                }
        """,
            "variables": {
                    "comicId": task.manga.identifier.split("||")[0],
                    "getComicNodeId": task.manga.identifier.split("||")[0]
                },
            "operationName": "GetManga"
        }

        manga = task.manga.to_manga()
        res = await manga.make_request(url="https://bato.to/ap2/", method="POST", body=payload)
        resjon = res.json()
        comic_data = resjon["data"]["get_comicNode"]["data"]


        chapters = []
        for chapter in resjon["data"]["get_pub_chapterList"]:

            try: groups = [group["data"].get("name", None) for group in chapter["data"]["groupNodes"] if group] if chapter["data"]["groupNodes"] else []
            except: groups = []
            chapters.append(
                Chapter(
                    source_site="BatoTo",
                    identifier=f"{chapter['id']}",
                    title=chapter["data"]["title"],
                    chapter=str(chapter["data"]["serial"]),
                    volume=str(chapter["data"]["volume"]),
                    date=dateparser.parse(str(chapter["data"]["datePublic"])).strftime("%Y-%m-%d") if chapter["data"]["datePublic"] else None,
                    groups=groups,
                    language=comic_data["tranLang"],
                ) 
            )
        manga.titles = (comic_data.get("altNames") or []) + [comic_data["name"]]
        manga.staff = (comic_data.get("artists") or []) + (comic_data.get("authors") or [])
        manga.tags = comic_data.get("genres") or []
        manga.chapters = chapters
        return task.response(manga=manga)
