from django.db.models import Count, Q, QuerySet
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from django.core.cache import cache

from apps.blog.models import Post

CACHE_TIMEOUT = 60 * 10 # ten minutes
CATEGORIES_CACHE_KEY = 'categories'
TAGS_CACHE_KEY = 'tags'

class PostLookupMixin:
    def post_queryset(self) -> QuerySet[Post]:
        return (
            Post.objects
            .select_related('author', 'category')
            .prefetch_related('tags')
            .annotate(comments_count=Count('comment'))
        )

    def get_post_or_404(self, request: Request, pk: str, published_only: bool = False) -> Post:
        condition = Q(status=Post.Status.PUBLISHED)
        if not published_only and request.user.is_authenticated:
            condition |= Q(author=request.user)
        return get_object_or_404(self.post_queryset().filter(condition), pk=pk)

class CachedListMixin:
    cache_key : str
    serializer_class : type[BaseSerializer]

    def get_queryset(self) -> QuerySet:
        raise NotImplementedError

    def list(self, request: Request, *args, **kwargs) -> Response:
        data = cache.get(self.cache_key)
        if data is None:
            data = self.serializer_class(self.get_queryset(), many=True).data
            cache.set(self.cache_key, data, CACHE_TIMEOUT)
        return Response(data, status=status.HTTP_200_OK)
