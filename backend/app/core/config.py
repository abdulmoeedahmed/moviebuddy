"""Application settings, loaded from environment variables / the .env file."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The website's copy on Vercel; it calls this API directly, so CORS always allows it
VERCEL_SITE = "https://moviebuddypk.vercel.app"

def _sqlalchemy_url(url: str | None) -> str | None:
    """Accept the plain URLs hosting providers hand out (postgres://, postgresql://)
    and point SQLAlchemy at the psycopg 3 driver."""
    if not url:
        return url
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MovieBuddy API"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    # postgresql+psycopg://USER:PASSWORD@HOST:PORT/DBNAME
    database_url: str
    test_database_url: str | None = None

    # JWT
    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Cinema operations
    timezone: str = "Asia/Karachi"            # local time used for "shows on date X"
    cleaning_minutes: int = 20                # added to a movie's runtime to get a show's end time
    seat_hold_minutes: int = 10               # how long a pending booking holds its seats
    max_seats_per_booking: int = 10
    cancellation_cutoff_minutes: int = 120    # confirmed bookings can be cancelled until this long before the show
    hold_sweep_interval_seconds: int = 60     # background release of expired holds; 0 disables it

    # Comma-separated list of allowed frontend origins (only needed when the website
    # is hosted on a different domain than the API)
    cors_origins: str = "http://localhost:5173"

    # Folder with the built React site (frontend/dist). When set and present, the API
    # also serves the website, so one service = one link. Set in the Docker image.
    frontend_dist: str | None = None

    @field_validator("database_url", "test_database_url")
    @classmethod
    def normalise_db_url(cls, v: str | None) -> str | None:
        return _sqlalchemy_url(v)

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        # The Vercel copy of the website calls this API straight from the browser
        if VERCEL_SITE not in origins:
            origins.append(VERCEL_SITE)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
