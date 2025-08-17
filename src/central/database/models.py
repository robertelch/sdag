from tortoise import Tortoise, fields, models
from tortoise.models import Model
from tortoise.contrib.pydantic import pydantic_model_creator
from tortoise.contrib.postgres.fields import ArrayField

class ScanGroup(models.Model):
    id = fields.IntField(pk=True)
    slug = fields.CharField(max_length=255, unique=True)
    names = ArrayField(element_type='text')

class Manga(models.Model):
    id = fields.IntField(pk=True)
    source_site = fields.CharField(max_length=255)
    identifier = fields.CharField(max_length=255)
    mangabaka_id = fields.CharField(max_length=255, null=True)

class Chapter(models.Model):
    id = fields.IntField(pk=True)
    manga = fields.ForeignKeyField("models.Manga", related_name="chapters")
    source_site = fields.CharField(max_length=255, null=True)
    identifier = fields.CharField(max_length=255, null=True)
    title = fields.TextField(null=True)
    chapter = fields.CharField(max_length=255, null=True)
    volume = fields.CharField(max_length=255, null=True)
    date = fields.CharField(max_length=255, null=True)
    groups = fields.ManyToManyField("models.ScanGroup")
    language = fields.CharField(max_length=255, null=True)


class ArchivedRequest(Model):
    id = fields.IntField(pk=True)
    url = fields.TextField()
    body = fields.JSONField(null=True)
    method = fields.CharField(max_length=10)
    request_body_hash = fields.CharField(max_length=64)
    status_code = fields.IntField()

class Mangabaka(Model):
    identifier = fields.CharField(pk=True, max_length=255)
    titles = ArrayField(element_type='text', null=True)
    publishers = ArrayField(element_type='text', null=True)
    staff = ArrayField(element_type='text', null=True)
    tags = ArrayField(element_type='text', null=True)
    class Meta:
        table = "mangabaka"

# Initialize models
Tortoise.init_models(["database.models"], "models")

# Create Pydantic models
ArchivedRequestPydantic = pydantic_model_creator(ArchivedRequest, name="ArchivedRequest")
ChapterPydantic = pydantic_model_creator(Chapter, name="Chapter")
MangaPydantic = pydantic_model_creator(Manga, name="Manga")
MangabakaPydantic = pydantic_model_creator(Mangabaka, name="Mangabaka")