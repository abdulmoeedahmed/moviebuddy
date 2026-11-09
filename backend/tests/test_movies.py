"""Tests for /api/v1/movies/*"""

import pytest

from tests.conftest import API

DUNE = {
    "title": "Dune: Part Two",
    "tagline": "Long live the fighters.",
    "synopsis": "Paul Atreides unites with Chani and the Fremen.",
    "duration_minutes": 166,
    "certificate": "PG-13",
    "genres": ["Sci-Fi", "Adventure", "Drama", " sci-fi "],   # duplicate is removed
    "director": "Denis Villeneuve",
    "cast_members": ["Timothée Chalamet", "Zendaya"],
    "rating": 8.5,
    "release_date": "2024-03-01",
    "status": "now_showing",
    "poster_url": "https://example.com/dune.jpg",
}

MOVIES = [
    DUNE,
    {"title": "Inside Out 2", "duration_minutes": 96, "certificate": "PG", "genres": ["Animation", "Family"],
     "director": "Kelsey Mann", "cast_members": ["Amy Poehler"], "rating": 7.6,
     "release_date": "2024-06-14", "status": "now_showing"},
    {"title": "The Wild Robot", "duration_minutes": 102, "certificate": "PG", "genres": ["Animation", "Sci-Fi"],
     "director": "Chris Sanders", "cast_members": ["Lupita Nyong'o", "Pedro Pascal"], "rating": 8.2,
     "release_date": "2024-09-27", "status": "now_showing"},
    {"title": "Frozen III", "duration_minutes": 105, "certificate": "PG", "genres": ["Animation", "Musical"],
     "release_date": "2027-11-24", "status": "coming_soon"},
    {"title": "Old Classic", "duration_minutes": 120, "certificate": "G", "genres": ["Drama"],
     "rating": 9.0, "release_date": "1990-01-01", "status": "archived"},
]


@pytest.fixture
def seeded(client, admin_headers):
    for m in MOVIES:
        res = client.post(f"{API}/movies", json=m, headers=admin_headers)
        assert res.status_code == 201, res.text
    return admin_headers


def titles(res) -> list[str]:
    return [m["title"] for m in res.json()["items"]]


# ------------------------------------------------------------------ create --
class TestCreate:
    def test_admin_creates_movie(self, client, admin_headers):
        res = client.post(f"{API}/movies", json=DUNE, headers=admin_headers)
        assert res.status_code == 201, res.text
        body = res.json()
        assert body["slug"] == "dune-part-two"                 # generated from title
        assert body["genres"] == ["Sci-Fi", "Adventure", "Drama"]
        assert body["rating"] == 8.5
        assert body["cast_members"][0] == "Timothée Chalamet"
        assert res.headers["Location"] == "/api/v1/movies/dune-part-two"

    def test_explicit_slug(self, client, admin_headers):
        res = client.post(f"{API}/movies", json={**DUNE, "slug": "dune-2"}, headers=admin_headers)
        assert res.status_code == 201 and res.json()["slug"] == "dune-2"

    def test_requires_login(self, client):
        assert client.post(f"{API}/movies", json=DUNE).status_code == 401

    def test_customer_forbidden(self, client, customer_headers):
        res = client.post(f"{API}/movies", json=DUNE, headers=customer_headers)
        assert res.status_code == 403
        assert res.json()["error"]["code"] == "FORBIDDEN"

    def test_duplicate_slug_409(self, client, admin_headers):
        client.post(f"{API}/movies", json=DUNE, headers=admin_headers)
        res = client.post(f"{API}/movies", json=DUNE, headers=admin_headers)
        assert res.status_code == 409

    @pytest.mark.parametrize(
        "patch, field",
        [
            ({"duration_minutes": 0}, "duration_minutes"),
            ({"certificate": "XYZ"}, "certificate"),
            ({"rating": 11}, "rating"),
            ({"rating": 7.55}, "rating"),
            ({"slug": "Bad Slug!"}, "slug"),
            ({"poster_url": "not a url"}, "poster_url"),
            ({"release_date": "2024-13-45"}, "release_date"),
            ({"title": "   "}, "title"),
            ({"status": "playing"}, "status"),
        ],
    )
    def test_field_validation(self, client, admin_headers, patch, field):
        res = client.post(f"{API}/movies", json={**DUNE, **patch}, headers=admin_headers)
        assert res.status_code == 422, res.text
        assert field in {d["field"] for d in res.json()["error"]["details"]}

    def test_runtime_tba_only_before_release(self, client, admin_headers):
        upcoming = {"title": "Hexed", "certificate": "PG", "release_date": "2026-11-25", "status": "coming_soon"}
        res = client.post(f"{API}/movies", json=upcoming, headers=admin_headers)
        assert res.status_code == 201 and res.json()["duration_minutes"] is None
        released = {**upcoming, "title": "Clayface", "status": "now_showing"}
        assert client.post(f"{API}/movies", json=released, headers=admin_headers).status_code == 422
        # can't be marked released until the runtime is known
        assert client.patch(f"{API}/movies/hexed", json={"status": "now_showing"}, headers=admin_headers).status_code == 422
        ok = client.patch(f"{API}/movies/hexed", json={"status": "now_showing", "duration_minutes": 100}, headers=admin_headers)
        assert ok.status_code == 200 and ok.json()["duration_minutes"] == 100

    def test_coming_soon_cannot_have_rating(self, client, admin_headers):
        res = client.post(f"{API}/movies", json={**DUNE, "status": "coming_soon"}, headers=admin_headers)
        assert res.status_code == 422


# -------------------------------------------------------------------- read --
class TestRead:
    def test_get_by_slug(self, client, seeded):
        res = client.get(f"{API}/movies/inside-out-2")
        assert res.status_code == 200 and res.json()["title"] == "Inside Out 2"

    def test_get_missing_is_404(self, client):
        res = client.get(f"{API}/movies/no-such-movie")
        assert res.status_code == 404
        assert res.json()["error"]["code"] == "NOT_FOUND"

    def test_get_invalid_slug_is_422(self, client):
        assert client.get(f"{API}/movies/Not_A_Slug").status_code == 422

    def test_list_hides_archived_and_sorts_by_rating(self, client, seeded):
        res = client.get(f"{API}/movies")
        assert res.status_code == 200
        body = res.json()
        assert body["total"] == 4
        assert titles(res) == ["Dune: Part Two", "The Wild Robot", "Inside Out 2", "Frozen III"]

    def test_filter_by_status(self, client, seeded):
        assert titles(client.get(f"{API}/movies", params={"status": "coming_soon"})) == ["Frozen III"]
        assert titles(client.get(f"{API}/movies", params={"status": "archived"})) == ["Old Classic"]

    def test_filter_by_genre(self, client, seeded):
        res = client.get(f"{API}/movies", params={"genre": "Animation", "sort": "title"})
        assert titles(res) == ["Frozen III", "Inside Out 2", "The Wild Robot"]

    @pytest.mark.parametrize(
        "q, expected",
        [
            ("pascal", ["The Wild Robot"]),        # cast
            ("VILLENEUVE", ["Dune: Part Two"]),    # director, case-insensitive
            ("inside", ["Inside Out 2"]),          # title
            ("musical", ["Frozen III"]),           # genre
            ("%", []),                             # wildcard characters are literal
            ("zzz", []),
        ],
    )
    def test_search(self, client, seeded, q, expected):
        assert titles(client.get(f"{API}/movies", params={"q": q})) == expected

    def test_pagination(self, client, seeded):
        res = client.get(f"{API}/movies", params={"page": 2, "page_size": 3, "sort": "title"})
        body = res.json()
        assert body["total"] == 4 and body["pages"] == 2 and body["page"] == 2
        assert titles(res) == ["The Wild Robot"]

    def test_invalid_query_params(self, client):
        assert client.get(f"{API}/movies", params={"page": 0}).status_code == 422
        assert client.get(f"{API}/movies", params={"page_size": 500}).status_code == 422
        assert client.get(f"{API}/movies", params={"sort": "bogus"}).status_code == 422

    def test_genres(self, client, seeded):
        res = client.get(f"{API}/movies/genres")
        assert res.json() == ["Adventure", "Animation", "Drama", "Family", "Musical", "Sci-Fi"]


# ------------------------------------------------------------------ update --
class TestUpdate:
    def test_partial_update(self, client, seeded):
        res = client.patch(f"{API}/movies/inside-out-2", json={"rating": 7.9, "tagline": None}, headers=seeded)
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["rating"] == 7.9 and body["tagline"] is None
        assert body["title"] == "Inside Out 2"                  # untouched

    def test_change_slug(self, client, seeded):
        res = client.patch(f"{API}/movies/inside-out-2", json={"slug": "inside-out-two"}, headers=seeded)
        assert res.status_code == 200
        assert client.get(f"{API}/movies/inside-out-two").status_code == 200
        assert client.get(f"{API}/movies/inside-out-2").status_code == 404

    def test_slug_conflict_409(self, client, seeded):
        res = client.patch(f"{API}/movies/inside-out-2", json={"slug": "dune-part-two"}, headers=seeded)
        assert res.status_code == 409

    def test_null_for_required_field_422(self, client, seeded):
        res = client.patch(f"{API}/movies/inside-out-2", json={"title": None}, headers=seeded)
        assert res.status_code == 422

    def test_empty_body_422(self, client, seeded):
        assert client.patch(f"{API}/movies/inside-out-2", json={}, headers=seeded).status_code == 422

    def test_rating_rule_checked_against_stored_data(self, client, seeded):
        # Inside Out 2 has a rating; moving it back to coming_soon must fail.
        res = client.patch(f"{API}/movies/inside-out-2", json={"status": "coming_soon"}, headers=seeded)
        assert res.status_code == 422
        assert client.get(f"{API}/movies/inside-out-2").json()["status"] == "now_showing"

    def test_customer_forbidden_and_missing_404(self, client, seeded, customer_headers):
        assert client.patch(f"{API}/movies/inside-out-2", json={"rating": 1}, headers=customer_headers).status_code == 403
        assert client.patch(f"{API}/movies/nope", json={"rating": 1}, headers=seeded).status_code == 404


# ------------------------------------------------------------------ delete --
class TestDelete:
    def test_delete(self, client, seeded):
        res = client.delete(f"{API}/movies/frozen-iii", headers=seeded)
        assert res.status_code == 204 and res.content == b""
        assert client.get(f"{API}/movies/frozen-iii").status_code == 404
        assert client.delete(f"{API}/movies/frozen-iii", headers=seeded).status_code == 404

    def test_customer_forbidden(self, client, seeded, customer_headers):
        assert client.delete(f"{API}/movies/frozen-iii", headers=customer_headers).status_code == 403

    def test_movie_with_shows_cannot_be_deleted(self, client, seeded, db_conn):
        db_conn.execute("INSERT INTO cinemas (name, address, area) VALUES ('C', 'A', 'Clifton')")
        db_conn.execute("INSERT INTO halls (cinema_id, name) VALUES (1, 'Hall 1')")
        db_conn.execute(
            "INSERT INTO shows (movie_id, hall_id, starts_at, ends_at, base_price) "
            "SELECT id, 1, now() + interval '1 day', now() + interval '1 day 3 hours', 1000 "
            "FROM movies WHERE slug = 'dune-part-two'"
        )
        res = client.delete(f"{API}/movies/dune-part-two", headers=seeded)
        assert res.status_code == 409
        assert "archived" in res.json()["error"]["message"]
        assert client.get(f"{API}/movies/dune-part-two").status_code == 200


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}


def test_unknown_route_uses_error_format(client):
    res = client.get(f"{API}/nope")
    assert res.status_code == 404 and res.json()["error"]["code"] == "NOT_FOUND"
