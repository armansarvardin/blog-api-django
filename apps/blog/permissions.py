from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.blog.models import Post

DELETE_METHOD = 'DELETE'


class IsAuthorOrStaffDelete(BasePermission):
    def has_object_permission(self, request: Request, view: APIView, obj: Post) -> bool:
        if obj.author_id == request.user.pk:
            return True
        return request.method == DELETE_METHOD and request.user.is_staff
