import re
import bs4
import dateparser
from XRM.lxml import Filter
from scrapers.base import ScraperBase
from shared.tasks import ScrapePageTask, ScrapeMangaTask, ScrapeMangaResponse, ScrapePageResponse
from shared.models import MangaPage, Chapter, MangaPageWithRequester, MangaWithRequester, InitialRequester
import re
class MangaKatana(ScraperBase):
    async def _scrape_page(self, task: ScrapePageTask) -> ScrapePageResponse:
        initial = InitialRequester(source_site="MangaKatana")
        selector, _ = await initial.make_request_for_XRM(f"https://mangakatana.com/manga/page/{task.page}?filter=1&include=4-koma_action_adult_adventure_artbook_award-winning_comedy_cooking_doujinshi_drama_ecchi_erotica_fantasy_gender-bender_gore_harem_historical_horror_isekai_josei_loli_manhua_manhwa_martial-arts_mecha_medical_music_mystery_one-shot_overpowered-mc_psychological_reincarnation_romance_school-life_sci-fi_seinen_sexual-violence_shota_shoujo_shoujo-ai_shounen_shounen-ai_slice-of-life_sports_super-power_supernatural_survival_time-travel_tragedy_webtoon_yaoi_yuri&include_mode=or&bookmark_opts=off&chapters=1&order=az", "GET")

        identifiers = selector.descendants("div").filter(Filter.equals("id","book_list")).descendants("h3").nth_descendant("a", 1).get_attribute("href").split_and_index("/", -1)
        print(identifiers)
        return task.response(
            pages=initial.to_manga_pages(identifiers),
            last=not bool(identifiers)
        )

    async def _scrape_manga(self, task: ScrapeMangaTask) -> ScrapeMangaResponse:
        page = task.manga
        manga: MangaWithRequester = page.to_manga()
        selector, _ = await manga.make_request_for_XRM(f"https://mangakatana.com/manga/{manga.identifier}", "GET")
        
        manga.staff = selector.descendants("div").filter(Filter.text_equals("Author(s) / Artist(s):")).parent().descendants("a").text().as_list()
        manga.tags = selector.descendants("div").filter(Filter.text_equals("Genres:")).parent().descendants("a").text().as_list()
        alt_titles = selector.descendants("div").filter(Filter.contains("class","alt_name")).text().split(";").as_list()
        manga.titles = selector.descendants("h1").filter(Filter.contains("class","heading")).text().as_list() + alt_titles

        chapter_divs = selector.descendants("div").filter(Filter.contains("class","chapters")).descendants("div").filter(Filter.contains("class","chapter"))
        chapter_a_tags = chapter_divs.nth_child("a",1)
        chapter_identifiers = chapter_a_tags.get_attribute("href").split_and_index("/",-1).as_list()
        chapter_titles = [s.partition(":")[2] for s in chapter_a_tags.text()]
        chapter_numbers = [(match.group() if (match := re.search(r'\d+(?:\.\d+)?', s.partition(":")[0])) else None) for s in chapter_a_tags.text() ]
        
        chapter_times = chapter_divs.parent().parent().descendants("div").filter(Filter.contains("class","update_time")).text().as_list()

        manga.chapters = [Chapter(
            source_site="MangaKatana",
            identifier=chapter_identifiers[i],
            title=chapter_titles[i],
            chapter=chapter_numbers[i],
            volume=None,
            date=dateparser.parse(chapter_times[i]).strftime("%Y-%m-%d"),
            groups=None,
            language="en"
        ) for i in range(len(chapter_divs))]

        return task.response(manga=manga)
