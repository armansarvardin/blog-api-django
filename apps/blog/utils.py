from collections.abc import Callable

from django.utils.text import slugify

SLUG_FALLBACK = 'post'
FIRST_SLUG_SUFFIX = 2


def build_unique_slug(text: str, is_taken: Callable[[str], bool]) -> str:
    base = slugify(text) or SLUG_FALLBACK
    slug = base
    suffix = FIRST_SLUG_SUFFIX
    while is_taken(slug):
        slug = f'{base}-{suffix}'
        suffix += 1
    return slug
