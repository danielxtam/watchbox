"""Pydantic models: the shape of every request and response.

FastAPI turns these into the OpenAPI spec (and the /docs page), which can
later be used to generate matching TypeScript types for the frontend.
"""

from typing import Annotated

from pydantic import BaseModel, Field

MediaId = Annotated[int, Field(ge=1)]


class MediaSummary(BaseModel):
    media_id: int
    title: str
    release_year: int
    duration_minutes: int | None
    genres: list[str]


class ActorRef(BaseModel):
    actor_id: int
    actor_name: str


class MediaDetail(MediaSummary):
    cast: list[ActorRef]


class MediaPage(BaseModel):
    items: list[MediaSummary]
    total: int
    limit: int
    offset: int


class GenreOut(BaseModel):
    genre_id: int
    genre_name: str
    media_count: int


class ActorSummary(ActorRef):
    media_count: int


class ActorPage(BaseModel):
    items: list[ActorSummary]
    total: int
    limit: int
    offset: int


class ActorDetail(ActorRef):
    filmography: list[MediaSummary]


class MediaIds(BaseModel):
    """IDs from an imported list. Duplicates are ignored."""

    media_ids: Annotated[list[MediaId], Field(max_length=1000)]


class LookupResult(BaseModel):
    items: list[MediaSummary]
    missing_ids: list[int]


class GenreCount(BaseModel):
    genre: str
    count: int


class ActorCount(ActorRef):
    count: int


class DecadeCount(BaseModel):
    decade: int
    count: int


class StatsOut(BaseModel):
    media_count: int
    missing_ids: list[int]
    total_runtime_minutes: int
    average_runtime_minutes: float | None
    unknown_runtime_count: int
    average_release_year: float | None
    longest: MediaSummary | None
    shortest: MediaSummary | None
    genres: list[GenreCount]
    top_actors: list[ActorCount]
    decades: list[DecadeCount]
