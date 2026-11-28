from collections.abc import Callable
from datetime import timedelta
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import connection
from django.db.models import Count, Model, QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.auths.models import BlogUser
from apps.blog.models import Post
from apps.blog.queries import QUERIES

PREVIEW_ROWS = 5
MUTATING_QUERIES = frozenset(range(40, 45))
SAMPLE_DAYS = 30
SAMPLE_PERIOD_DAYS = 90
SAMPLE_MIN_POSTS = 10
SAMPLE_NAME_PREFIX_LENGTH = 3
FALLBACK_WORD = "the"
FALLBACK_EMAIL = "nobody@example.com"
FALLBACK_SLUG = "missing-post"
FALLBACK_TAG_SLUGS = ("python", "django")


def _first_title_word() -> str:
    title = Post.objects.values_list("title", flat=True).order_by("pk").first()
    return title.split()[0] if title else FALLBACK_WORD


def _sample_post_slug() -> dict[str, str]:
    slug = Post.objects.values_list("slug", flat=True).order_by("pk").first()
    return {"slug": slug or FALLBACK_SLUG}


def _sample_author_email() -> dict[str, str]:
    email = (
        Post.objects.filter(status=Post.Status.PUBLISHED)
        .values_list("author__email", flat=True)
        .order_by("pk")
        .first()
    )
    return {"email": (email or FALLBACK_EMAIL).upper()}


def _sample_email_domain() -> dict[str, str]:
    email = BlogUser.objects.values_list("email", flat=True).order_by("pk").first()
    return {"domain": (email or FALLBACK_EMAIL).split("@")[-1]}


def _sample_current_month() -> dict[str, int]:
    now = timezone.now()
    return {"year": now.year, "month": now.month}


def _sample_period() -> dict[str, Any]:
    today = timezone.localdate()
    return {"start": today - timedelta(days=SAMPLE_PERIOD_DAYS), "end": today}


def _sample_tag_pair() -> dict[str, str]:
    post = (
        Post.objects.annotate(tag_count=Count("tags"))
        .filter(tag_count__gte=len(FALLBACK_TAG_SLUGS))
        .order_by("pk")
        .first()
    )
    slugs = list(post.tags.values_list("slug", flat=True)[:2]) if post else FALLBACK_TAG_SLUGS
    return {"first_slug": slugs[0], "second_slug": slugs[1]}


def _sample_full_name() -> dict[str, str]:
    user = BlogUser.objects.order_by("pk").first()
    if user is None:
        return {"text": FALLBACK_WORD}
    return {"text": f"{user.first_name} {user.last_name[:SAMPLE_NAME_PREFIX_LENGTH]}".lower()}


QUERY_ARGUMENTS: dict[int, dict[str, Any] | Callable[[], dict[str, Any]]] = {
    4: _sample_post_slug,
    7: {"page": 2},
    8: lambda: {"word": _first_title_word()},
    9: _sample_email_domain,
    11: {"slugs": ["python", "django", "devops"]},
    12: _sample_current_month,
    13: {"days": SAMPLE_DAYS},
    14: _sample_period,
    15: _sample_author_email,
    16: {"tag_slug": "python"},
    17: {"category_slug": "python"},
    21: _sample_tag_pair,
    22: lambda: {"text": _first_title_word()},
    34: {"min_posts": SAMPLE_MIN_POSTS},
    37: _sample_full_name,
    40: {"name": "Django ORM"},
    41: {"days": SAMPLE_DAYS},
    42: {"category_slug": "python", "tag_slug": "django"},
    43: {"source_slug": "testing", "target_slug": "python"},
}


class Command(BaseCommand):
    help = "Run the ORM queries from apps/blog/queries.py."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--number", type=int, help="Run only the query with this number")
        parser.add_argument(
            "--sql", action="store_true", help="Print the SQL sent to the database"
        )

    def handle(self, *args: Any, **options: Any) -> None:
        number: int | None = options["number"]
        if number is None:
            numbers = [n for n in sorted(QUERIES) if n not in MUTATING_QUERIES]
        elif number in QUERIES:
            numbers = [number]
        else:
            raise CommandError(f"Query #{number} does not exist. Choose from 1 to {max(QUERIES)}")

        for index, query_number in enumerate(numbers):
            if index:
                self.stdout.write("")
            self._run(query_number, options["sql"])

    def _run(self, number: int, show_sql: bool) -> None:
        function = QUERIES[number]
        arguments = QUERY_ARGUMENTS.get(number, {})
        if callable(arguments):
            arguments = arguments()

        with CaptureQueriesContext(connection) as context:
            result = function(**arguments)
            rows = list(result) if isinstance(result, QuerySet) else None

        count = len(context.captured_queries)
        label = "query" if count == 1 else "queries"
        title = f"#{number} {function.__name__} — {count} SQL {label}"
        self.stdout.write(self.style.MIGRATE_HEADING(title))
        if show_sql:
            for captured in context.captured_queries:
                self.stdout.write(self.style.SQL_KEYWORD(captured["sql"]))

        if rows is not None:
            self._write_rows(rows, list(result.query.annotations))
        elif isinstance(result, list):
            self._write_rows(result, [])
        elif isinstance(result, dict):
            for key, value in result.items():
                if isinstance(value, list):
                    value = f"{value[:PREVIEW_ROWS]} ({self._rows_label(len(value))})"
                self.stdout.write(f"  {key}: {value}")
        else:
            self.stdout.write(f"  {result}")

    def _write_rows(self, rows: list[Any], annotations: list[str]) -> None:
        for row in rows[:PREVIEW_ROWS]:
            self.stdout.write(f"  {self._format_row(row, annotations)}")
        self.stdout.write(f"  ({self._rows_label(len(rows))})")

    @staticmethod
    def _rows_label(count: int) -> str:
        return f"{count} row" if count == 1 else f"{count} rows"

    @staticmethod
    def _format_row(row: Any, annotations: list[str]) -> str:
        if isinstance(row, Model) and annotations:
            return f"{row} {({name: getattr(row, name) for name in annotations})}"
        return str(row)
