from rest_framework import serializers

from apps.auths.models import BlogUser
from apps.blog.models import Category, Comment, Post, Tag


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlogUser
        fields = ('id', 'first_name', 'last_name')


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class PostListSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = ('id', 'title', 'slug', 'author', 'category', 'tags', 'comments_count', 'created_at')


class PostDetailSerializer(PostListSerializer):
    class Meta(PostListSerializer.Meta):
        fields = (*PostListSerializer.Meta.fields, 'body', 'updated_at')


class PostWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = ('title', 'body', 'category', 'tags', 'status')
        extra_kwargs = {'tags': {'required': False, 'allow_empty': True}}


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'author', 'body', 'created_at')
