import json
import os
import urllib.error
import urllib.parse
import urllib.request

from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY", "")

_BASE_URL = f"{SUPABASE_URL}/rest/v1"


class DatabaseError(Exception):
    pass


def _headers(extra=None):
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if extra:
        headers.update(extra)
    return headers


def _request(method, path, params=None, json_body=None, headers=None):
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise DatabaseError(
            "Supabase credentials are not configured. "
            "Add SUPABASE_URL and SUPABASE_ANON_KEY to the .env file."
        )

    query = ""
    if params:
        query = "?" + urllib.parse.urlencode(params)

    url = f"{_BASE_URL}/{path}{query}"

    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers=_headers(headers),
        method=method,
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read()
            return json.loads(raw) if raw else []
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        raise DatabaseError(
            f"Supabase {method} {path} failed ({error.code}): {body[:300]}"
        ) from error
    except urllib.error.URLError as error:
        raise DatabaseError(
            f"Cannot reach Supabase: {error.reason}"
        ) from error


# ============================================================
# GENERIC HELPERS
# ============================================================

def list_all(table, order_by="id"):
    return _request(
        "GET",
        table,
        params={
            "select": "*",
            "order": f"{order_by}.asc",
        },
    )


def get_row(table, row_id):
    rows = _request(
        "GET",
        table,
        params={
            "select": "*",
            "id": f"eq.{row_id}",
        },
    )
    return rows[0] if rows else None


def insert_row(table, data):
    rows = _request(
        "POST",
        table,
        json_body=data,
        headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def update_row(table, row_id, data):
    rows = _request(
        "PATCH",
        table,
        params={"id": f"eq.{row_id}"},
        json_body=data,
        headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def delete_row(table, row_id):
    _request(
        "DELETE",
        table,
        params={"id": f"eq.{row_id}"},
    )


def count_rows(table):
    url = f"{_BASE_URL}/{table}?select=id"
    request = urllib.request.Request(
        url,
        headers=_headers(
            {"Prefer": "count=exact", "Range": "0-0"}
        ),
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            content_range = response.headers.get(
                "Content-Range",
                "*/0"
            )
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        raise DatabaseError(
            f"Supabase count {table} failed ({error.code}): {body[:300]}"
        ) from error
    except urllib.error.URLError as error:
        raise DatabaseError(
            f"Cannot reach Supabase: {error.reason}"
        ) from error

    try:
        return int(content_range.split("/")[-1])
    except ValueError:
        return 0


def find_user_by_username(username):
    rows = _request(
        "GET",
        "users",
        params={
            "select": "*",
            "username": f"eq.{username}",
        },
    )
    return rows[0] if rows else None