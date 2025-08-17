from scrapers.MangaDoom import MangaDoom
from scrapers.KaliScan import KaliScan
from scrapers.MangaGo import MangaGo
from scrapers.WeebCentral import WeebCentral
from scrapers.BatoTo import BatoTo
from scrapers.MangaFire import MangaFire
from scrapers.MangaPark import MangaPark
from scrapers.MangaBuddy import MangaBuddy
from scrapers.LikeManga import LikeManga
from scrapers.MangaKatana import MangaKatana
from scrapers.MangaNato import MangaNato
from scrapers.MangaFox import MangaFox
from scrapers.MangaHub import MangaHub
from scrapers.MangaTaro import MangaTaro
from scrapers.MangaPub import MangaPub
from scrapers.base import ScraperBase
from scrapers.AtsuMaru import AtsuMaru
from scrapers.MangaBTT import MangaBTT
from scrapers.NineKon import NineKon
from scrapers.GodaComic import GodaComic
from scrapers.MangaGeko import MangaGeko
from scrapers.MangaTown import MangaTown
from scrapers.ZinManga import ZinManga
from scrapers.NovaManga import NovaManga
from scrapers.CoffeeManga import CoffeeManga
from scrapers.Madara import create_madara
from scrapers.DynastyReader import DynastyReader
from scrapers.MangaFreak import MangaFreak
from scrapers.Taadd import Taadd
from yaml_scrapers.base import YamlScraper
MangaRead = create_madara("https://www.mangaread.org", "MangaRead")
CoffeeMangaMadara = create_madara("https://coffeemanga.io", "CoffeeMangaMadara")
KissManga = create_madara("https://kissmanga.in", "KissManga")
MangaOwl = create_madara("https://mangaowl.io", "MangaOwl", "read-1")
ToonClash = create_madara("https://toonclash.com", "ToonClash")
LilyManga = create_madara("https://lilymanga.net", "LilyManga", "gl")
Toonily = create_madara("https://toonily.com", "Toonily", "serie")
WeebRook = create_madara("https://weebrook.com", "WeebRook", "toon")
MangaGoMs = create_madara("https://mangago.ms", "MangaGoMs", "read-manga")


SCRAPERS: dict[str, ScraperBase] = {
    "MangaFire": MangaFire(),
    "BatoTo": BatoTo(),
    "WeebCentral": WeebCentral(),
    "MangaPark": MangaPark(),
    "MangaGo": MangaGo(),
    "KaliScan": KaliScan(),
    "MangaBuddy": MangaBuddy(),
    "LikeManga": LikeManga(),
    "MangaKatana": MangaKatana(),
    "MangaNato": MangaNato(),
    "MangaFox": MangaFox(),
    "MangaHub": MangaHub(),
    "MangaTaro": MangaTaro(),
    "MangaPub": MangaPub(),
    "AtsuMaru": AtsuMaru(),
    "MangaBTT": MangaBTT(),
    "NineKon": NineKon(),
    "GodaComic": GodaComic(),
    "MangaGeko": MangaGeko(),
    "MangaTown": MangaTown(),
    "ZinManga": ZinManga(),
    "NovaManga": NovaManga(),
    "CoffeeManga": CoffeeManga(),
    "MangaRead": MangaRead(),
    "CoffeeMangaMadara": CoffeeMangaMadara(),
    "KissManga": KissManga(),
    "MangaOwl": MangaOwl(),
    "ToonClash": ToonClash(),
    "LilyManga": LilyManga(),
    "DynastyReader": DynastyReader(),
    "MangaFreak": MangaFreak(),
    "Taadd": Taadd(),
    "MangaGojo": YamlScraper("./yaml/MangaGojo.syaml"),
    "ComicManga": YamlScraper("./yaml/ComicManga.syaml"),
    "MangaHere": YamlScraper("./yaml/MangaHere.syaml"),
    "TodayManga": YamlScraper("./yaml/TodayManga.syaml"),
    "RawKuma": YamlScraper("./yaml/RawKuma.syaml"),
    "MangaDoom": MangaDoom(),
    "WeebRook": WeebRook(),
    "MangaGoMs": MangaGoMs(),

}