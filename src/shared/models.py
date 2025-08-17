import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
import hashlib
import json
import random
import time
from typing import Literal, Union
import cloudscraper
import requests
from XRM.lxml import Selector
from requests.adapters import HTTPAdapter
import tldextract

scrapers = defaultdict(cloudscraper.create_scraper)

@dataclass
class Chapter:
    source_site: str | None = None
    identifier: str | None = None
    title: str | None = None
    chapter: str | None = None
    volume: str | None = None
    date: str | None = None
    groups: list[str] | None = None
    language: str | None = None

class ArchiveRequesterMixin:
    def __post_init__(self):
        self._last_request_time: float = 0.0
        self._request_lock = asyncio.Lock()

    async def make_request(
        self,
        url: str,
        method: Literal["GET", "POST"],
        headers: dict = None,
        body: dict = None,
        params: dict = None,
        multipart: bool = False,
        allow_redirect: bool = True,
    ) -> requests.Response:
        async with self._request_lock:
            now = time.time()
            elapsed = now - self._last_request_time
            if elapsed < 1 or self._last_request_time == 0.0:
                await asyncio.sleep(1.0 - elapsed if self._last_request_time else 1.0)
            self._last_request_time = time.time()
            extracted = tldextract.extract(url)

            domain = f"{extracted.domain}.{extracted.suffix}"
            scraper = scrapers[domain]
            def do_request():
                if method == "GET":
                    return scraper.get(url, headers=headers, params=params, allow_redirects=allow_redirect)
                elif method == "POST" and not multipart:
                    return scraper.post(url, headers=headers, json=body, params=params, allow_redirects=allow_redirect)
                elif method == "POST" and multipart:
                    return scraper.post(url, headers=headers, data=body, params=params, allow_redirects=allow_redirect)
                else:
                    raise ValueError(f"Unsupported method: {method}")

            delay = 1
            for attempt in range(5):
                try:
                    return await asyncio.to_thread(do_request)
                except ConnectionRefusedError:
                    if attempt == 4:
                        raise
                    await asyncio.sleep(delay + random.uniform(0, 0.5))
                    delay *= 2

    async def make_request_for_XRM(
        self,
        url: str,
        method: Literal["GET", "POST"],
        headers: dict = None,
        body: dict = None,
        override_encoding: str = None,
        params: dict = None,
        multipart: bool = False,
        allow_redirect: bool = True
    ) -> tuple[Selector, requests.Response]:
        req = await self.make_request(url,method,headers,body,params, multipart=multipart,allow_redirect=allow_redirect)
        if override_encoding:
            req.encoding = override_encoding
        return (Selector.from_html_string(req.text), req)

class InitialRequester(ArchiveRequesterMixin):
    def __init__(self, source_site: str):
        self.source_site = source_site
        ArchiveRequesterMixin.__post_init__(self)

    def to_manga_pages(self, identifiers: list[str]):
        return [MangaPage(
            source_site=self.source_site,
            identifier=identifier,
        ) for identifier in identifiers]

@dataclass
class MangaPage:
    source_site: str
    identifier: str

    def to_manga(self):
        return MangaWithRequester(source_site=self.source_site, identifier=self.identifier)

    def __post_init__(self):
        pass

    def __hash__(self):
        return hash(f"p{self.source_site}:{self.identifier}")

class MangaPageWithRequester(ArchiveRequesterMixin, MangaPage):
    def __post_init__(self):
        MangaPage.__post_init__(self)
        ArchiveRequesterMixin.__post_init__(self)

@dataclass
class Manga:
    source_site: str
    identifier: str
    titles: list[str] = field(default_factory=list)
    staff: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    chapters: list[Chapter] = field(default_factory=list)

    def __hash__(self):
        return hash(f"m{self.source_site}:{self.identifier}")
    
    def __post_init__(self):
        pass

class MangaWithRequester(Manga,ArchiveRequesterMixin):
    def __post_init__(self):
        Manga.__post_init__(self)
        ArchiveRequesterMixin.__post_init__(self)

