"""Schemas for Admin -> Cinema listings (migration 026)."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.movie import Certificate, Slug


class ListingRunOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    started_at: datetime
    finished_at: datetime | None
    trigger: str
    ok: bool | None
    summary: dict


class ListingTitleOut(BaseModel):
    model_config = {"from_attributes": True}

    title_key: str
    sample_title: str
    suggested_title: str
    sources: list[str]
    details: dict
    last_seen: datetime


class ListingsOverview(BaseModel):
    running: bool
    daily: bool = Field(description="The check runs by itself every morning")
    runs: list[ListingRunOut]
    titles: list[ListingTitleOut] = Field(description="Titles the cinemas list that aren't on MovieBuddy yet")


class LinkTitle(BaseModel):
    title_key: str = Field(max_length=200)
    movie_slug: Slug


class IgnoreTitle(BaseModel):
    title_key: str = Field(max_length=200)


class CreateFromTitle(BaseModel):
    title_key: str = Field(max_length=200)
    title: str = Field(min_length=1, max_length=200)
    certificate: Certificate
