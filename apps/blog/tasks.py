from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from apps.blog.models import Comment

NEW_COMMENT_SUBJECT = 'New comment on "{title}"'
NEW_COMMENT_MESSAGE = '{first_name} {last_name} wrote:\n\n{body}'


@shared_task
def send_new_comment_email(comment_id: int) -> None:
    comment = Comment.objects.select_related('post__author', 'author').filter(pk=comment_id).first()
    if comment is None or comment.author_id == comment.post.author_id:
        return
    send_mail(
        NEW_COMMENT_SUBJECT.format(title=comment.post.title),
        NEW_COMMENT_MESSAGE.format(
            first_name=comment.author.first_name,
            last_name=comment.author.last_name,
            body=comment.body,
        ),
        settings.DEFAULT_FROM_EMAIL,
        [comment.post.author.email],
    )
