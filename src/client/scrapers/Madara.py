import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re

def first_or_none(seq, default=None):
    return seq[0] if seq else default

def create_madara(m_base_url: str, m_source_site: str, path: str = "manga", language: str = "en"):
    class Madara(ScraperBase):
        async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
            initial = InitialRequester(source_site=m_source_site)
            form = {
                'action': 'madara_load_more',
                'template': 'madara-core/content/content-archive',
                'page': str(task.page),
                'vars[paged]': '0',
                'vars[post_type]': 'wp-manga',
                'vars[posts_per_page]': '250'
            }
            url = f"{m_base_url}/wp-admin/admin-ajax.php"
            selector, g  = await initial.make_request_for_XRM(url, body=form, multipart=True, method="POST")
        
            identifiers = [idd.strip("/").split("/")[-1] for idd in selector.descendants("div").filter(Filter.contains("class","post-title")).nth_descendant("a",1).get_attribute("href")]
            if m_source_site == "MadaraDex": print(g.text)
            return task.response(
                pages=initial.to_manga_pages(identifiers),
                last=len(identifiers) < 250
            )


        async def get_ajax_chapters(self, manga: MangaWithRequester):
            chapter_selector, _ = await manga.make_request_for_XRM(f"{m_base_url}/{path}/{manga.identifier}/ajax/chapters", "POST")
            return chapter_selector.descendants("li").filter(Filter.contains("class","wp-manga-chapter"))


        async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
            page = task.manga
            manga: MangaWithRequester = page.to_manga()
            selector, _ = await manga.make_request_for_XRM(f"{m_base_url}/{path}/{manga.identifier}", "GET")


            auth = selector.descendants("h5").filter(Filter.text_contains("Author(s)")).parent().parent().descendants("a").text().strip().as_list()
            art = selector.descendants("h5").filter(Filter.text_contains("Artist(s)")).parent().parent().descendants("a").text().strip().as_list()
            manga.staff = list(set(auth + art))
            manga.tags = selector.descendants("h5").filter(Filter.text_contains("Genre(s)")).parent().parent().descendants("a").text().strip().as_list()
            alt_names = re.split(r"[;/•]", first_or_none(selector.descendants("h5").filter(Filter.text_contains("Alternative")).parent().parent().text().as_list(),"").replace("Alternative",""))
            manga.titles = selector.descendants("div").filter(Filter.contains("class","post-title")).text().strip().as_list() + alt_names

            chapter_placeholder = selector.descendants("*").filter(Filter.equals("id","manga-chapters-holder") & Filter.exists("data-id"))

            chapter_lis = await self.get_ajax_chapters(manga) if chapter_placeholder else selector.descendants("li").filter(Filter.contains("class","wp-manga-chapter"))

            chapter_numbers = [match.group() if (match := re.search(r'\d+(?:\.\d+)?', text)) else None for text in chapter_lis.nth_descendant("a",1).text()]
            chapter_identifiers = chapter_lis.nth_child("a",1).get_attribute("href")
            chapter_times = chapter_lis.descendants("span").filter(Filter.contains("class","chapter-release-date"))
            ch_times = []
            for time in chapter_times:
                if ct := time.descendants("i"):
                    ch_times.append(ct.text()[0])
                else:
                    ch_times.append(time.descendants("a").filter(Filter.contains("class","c-new-tag")).get_attribute("title").as_list()[0])
            ch_times = [dateparser.parse(g).strftime("%Y-%m-%d") for g in ch_times]
            
            manga.chapters = [Chapter(
                    source_site=m_source_site,
                    identifier=chapter_identifiers[i].strip("/").split("/")[-1],
                    title=None,
                    chapter=chapter_numbers[i],
                    volume=None,
                    date=ch_times[i],
                    groups=None,
                    language=language
                ) for i in range(len(chapter_lis))]

            return task.response(manga=manga)
    return Madara