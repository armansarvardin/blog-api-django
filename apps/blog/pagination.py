from rest_framework.pagination import PageNumberPagination

POSTS_PER_PAGE = 10


class PostPagination(PageNumberPagination):
    page_size = POSTS_PER_PAGE
