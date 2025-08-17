import asyncio
import json
import asyncpg
from tortoise import Tortoise
from database.models import *
from shared.models import Manga as MangaDataclass
from database.tortoise_config import TORTOISE_ORM
from threading import Thread
from typing import List
import time
import regex
from dashboard import send_message

def slugify_string(text: str):
    text = text.strip()
    text = regex.sub(r'\s+', '-', text)
    cleaned = regex.sub(r'[^\p{L}-]', '', text)
    return cleaned.lower()

def slugify_list(items):
    if not items:
        return []
    return [slugify_string(item) for item in items if item]

def find_best_match(manga, mangabaka_list, key=lambda x: x.titles):
    manga_values = set(slugify_list(key(manga)))
    overlaps = [
        len(manga_values & set(slugify_list(key(mb))))
        for mb in mangabaka_list
    ]

    if not overlaps:
        return False

    max_val = max(overlaps)
    if overlaps.count(max_val) != 1:
        return False  # Multiple entries share the same max overlap

    best_index = overlaps.index(max_val)
    return mangabaka_list[best_index]

async def find_mangabaka_exact(manga: MangaDataclass) -> Mangabaka | None:
    overlap_titles = slugify_list(manga.titles)

    mangabaka_list = await Mangabaka.filter(titles__overlap=overlap_titles)
    if len(mangabaka_list) == 1:
        return mangabaka_list[0].identifier
    else:
        closest_match = find_best_match(manga, mangabaka_list, lambda x: x.titles)
        if not closest_match: closest_match = find_best_match(manga, mangabaka_list, lambda x: x.tags)
        if not closest_match: closest_match = find_best_match(manga, mangabaka_list, lambda x: x.staff)
        if not closest_match: closest_match = mangabaka_list[0] if mangabaka_list else None
        if not closest_match: return closest_match
        return closest_match.identifier


class MangaSaver:
    def __init__(self, flush_interval: int = 5):
        self.flush_interval = flush_interval
        self.queue: List[MangaDataclass] = []
        self.lock = asyncio.Lock()
        self.loop = asyncio.new_event_loop()
        self.thread = Thread(target=self._start_loop, daemon=True)
        self.thread.start()
        asyncio.run_coroutine_threadsafe(self._init(), self.loop)
        asyncio.run_coroutine_threadsafe(self._periodic_flush(), self.loop)

    def _start_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    async def _init(self):
        await Tortoise.init(config=TORTOISE_ORM)
        await Tortoise.generate_schemas()

    async def save_manga_async(self, manga: MangaDataclass):
        asyncio.create_task(self._enqueue_manga(manga))

    async def _enqueue_manga(self, manga: MangaDataclass):
        async with self.lock:
            self.queue.append(manga)

    async def _periodic_flush(self):
        while True:
            await asyncio.sleep(self.flush_interval)
            await self._flush_queue()

    async def _flush_queue(self):
        async with self.lock:
            if not self.queue:
                return
            print(f"Flushing {len(self.queue)} mangas to the database.")
            mangas_to_save = self.queue.copy()
            self.queue.clear()

        for manga in mangas_to_save:
            await asyncio.create_task(self._save_manga(manga))

    async def _save_manga(self, manga: MangaDataclass):
        try:
            mb_id = await find_mangabaka_exact(manga)

            manga_db = await Manga.create(
                source_site=manga.source_site,
                identifier=manga.identifier,
                mangabaka_id=mb_id
            )

            async def upsert_scangroup(slug: str, name: str):
                instance, created = await ScanGroup.get_or_create(slug=slug, defaults={"names": [name]})
                if not created:
                    if name not in instance.names:
                        instance.names.append(name)
                        await instance.save(update_fields=["names"])
                return instance

            for ch in manga.chapters:
                volume_val = None if ch.volume == 'None' else ch.volume
                groups = []
                if ch.groups:
                    for group in ch.groups:
                        groups.append(await upsert_scangroup(slugify_string(group),group))

                cha = await Chapter.create(
                    manga=manga_db,
                    source_site=ch.source_site,
                    identifier=ch.identifier,
                    title=ch.title,
                    chapter=ch.chapter,
                    volume=volume_val,
                    date=ch.date,
                    language=ch.language,
                )
                if groups:
                    await cha.groups.add(*groups)

        
        except Exception as e:
            print(f"Error while flush: {e}")

        return manga_db
