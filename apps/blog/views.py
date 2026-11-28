from django.db.models import QuerySet
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.blog.mixins import PostLookupMixin, CATEGORIES_CACHE_KEY, CachedListMixin, TAGS_CACHE_KEY
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.pagination import PostPagination
from apps.blog.permissions import IsAuthorOrStaffDelete
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email
from apps.blog.utils import build_unique_slug
from apps.common.mixins import ValidationMixin

PUBLIC_ACTIONS = ('list', 'retrieve')
AUTHOR_ACTIONS = ('partial_update', 'destroy')
COMMENTS_ACTION = 'comments'
CATEGORY_QUERY_PARAM = 'category'


class CategoryViewSet(CachedListMixin, viewsets.ViewSet):
    permission_classes = [AllowAny]
    cache_key = CATEGORIES_CACHE_KEY
    serializer_class = CategorySerializer

    def get_queryset(self) -> QuerySet[Category]:
        return Category.objects.order_by('name')


class TagViewSet(CachedListMixin, viewsets.ViewSet):
    permission_classes = [AllowAny]
    cache_key = TAGS_CACHE_KEY
    serializer_class = TagSerializer

    def get_queryset(self) -> QuerySet[Tag]:
        return Tag.objects.order_by('name')


class PostViewSet(PostLookupMixin, ValidationMixin, viewsets.ViewSet):
    def get_permissions(self) -> list[BasePermission]:
        if self.action in PUBLIC_ACTIONS:
            return [AllowAny()]
        if self.action == COMMENTS_ACTION and self.request.method == 'GET':
            return [AllowAny()]
        if self.action in AUTHOR_ACTIONS:
            return [IsAuthenticated(), IsAuthorOrStaffDelete()]
        return super().get_permissions()

    def list(self, request: Request) -> Response:
        posts = self.post_queryset().filter(status=Post.Status.PUBLISHED).order_by('-created_at', '-id')
        category_slug = request.query_params.get(CATEGORY_QUERY_PARAM)
        if category_slug:
            posts = posts.filter(category__slug=category_slug)
        paginator = PostPagination()
        page = paginator.paginate_queryset(posts, request, view=self)
        return paginator.get_paginated_response(PostListSerializer(page, many=True).data)

    def retrieve(self, request: Request, pk: str) -> Response:
        post = self.get_post_or_404(request, pk)
        return Response(PostDetailSerializer(post).data, status=status.HTTP_200_OK)

    def create(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(PostWriteSerializer, data=request.data)
        slug = build_unique_slug(
            serializer.validated_data['title'],
            lambda candidate: Post.objects.filter(slug=candidate).exists(),
        )
        post = serializer.save(author=request.user, slug=slug)
        return self._detail_response(post.pk, status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str) -> Response:
        post = self._get_post_for_change(request, pk)
        serializer = self.get_valid_serializer(PostWriteSerializer, instance=post, data=request.data, partial=True)
        serializer.save()
        return self._detail_response(post.pk, status.HTTP_200_OK)

    def destroy(self, request: Request, pk: str) -> Response:
        self._get_post_for_change(request, pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get', 'post'], url_path='comments')
    def comments(self, request: Request, pk: str) -> Response:
        post = self.get_post_or_404(request, pk, published_only=True)
        if request.method == 'GET':
            comments = Comment.objects.filter(post=post).select_related('author').order_by('created_at', 'id')
            return Response(CommentSerializer(comments, many=True).data, status=status.HTTP_200_OK)
        serializer = self.get_valid_serializer(CommentSerializer, data=request.data)
        comment = serializer.save(post=post, author=request.user)
        send_new_comment_email.delay(comment.id)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def _get_post_for_change(self, request: Request, pk: str) -> Post:
        post = self.get_post_or_404(request, pk)
        self.check_object_permissions(request, post)
        return post

    def _detail_response(self, pk: int, status_code: int) -> Response:
        post = self.post_queryset().get(pk=pk)
        return Response(PostDetailSerializer(post).data, status=status_code)
