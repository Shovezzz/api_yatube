from http import HTTPStatus

import pytest
from rest_framework.test import APIClient

from posts.models import Comment, Post

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize('method', ('post', 'put', 'patch', 'delete'))
def test_groups_reject_writes(user_client, group_1, method):
    url = '/api/v1/groups/'
    if method != 'post':
        url += f'{group_1.pk}/'
    response = getattr(user_client, method)(
        url, {'title': 'Changed'}, format='json'
    )
    assert response.status_code == HTTPStatus.METHOD_NOT_ALLOWED
    group_1.refresh_from_db()
    assert group_1.title == 'Группа 1'


@pytest.mark.parametrize('method', ('get', 'post'))
def test_comments_require_existing_parent(user_client, method):
    response = getattr(user_client, method)(
        '/api/v1/posts/999999/comments/', {'text': 'Comment'}
    )
    assert response.status_code == HTTPStatus.NOT_FOUND
    assert not Comment.objects.exists()


@pytest.mark.parametrize('method', ('get', 'put', 'patch', 'delete'))
def test_comment_cannot_be_accessed_under_another_post(
    user_client, post, another_post, comment_1_post, method
):
    response = getattr(user_client, method)(
        f'/api/v1/posts/{another_post.pk}/comments/{comment_1_post.pk}/',
        {'text': 'Changed'},
    )
    assert response.status_code == HTTPStatus.NOT_FOUND
    comment_1_post.refresh_from_db()
    assert comment_1_post.post == post
    assert comment_1_post.text == 'Коммент 1'


@pytest.mark.parametrize('method', ('put', 'patch'))
@pytest.mark.parametrize('resource', ('post', 'comment'))
def test_update_cannot_reassign_author_or_parent(
    user_client, user, another_user, post, another_post,
    comment_1_post, method, resource
):
    url = f'/api/v1/posts/{post.pk}/'
    if resource == 'comment':
        url += f'comments/{comment_1_post.pk}/'
    response = getattr(user_client, method)(
        url,
        {
            'text': 'Changed',
            'author': another_user.username,
            'post': another_post.pk,
        },
        format='json',
    )
    assert response.status_code == HTTPStatus.OK
    assert response.json()['author'] == user.username
    obj = post if resource == 'post' else comment_1_post
    obj.refresh_from_db()
    assert obj.author == user
    assert obj.text == 'Changed'
    if resource == 'comment':
        assert response.json()['post'] == post.pk
        assert obj.post == post


@pytest.mark.parametrize('resource', ('post', 'comment'))
def test_create_ignores_supplied_author_and_parent(
    user_client, user, another_user, post, another_post, resource
):
    url = '/api/v1/posts/'
    if resource == 'comment':
        url += f'{post.pk}/comments/'
    response = user_client.post(
        url,
        {
            'text': 'Created',
            'author': another_user.username,
            'post': another_post.pk,
        },
        format='json',
    )
    assert response.status_code == HTTPStatus.CREATED
    data = response.json()
    assert data['author'] == user.username
    if resource == 'comment':
        assert data['post'] == post.pk
        assert Comment.objects.get(pk=data['id']).post == post
        assert set(data) == {'id', 'author', 'post', 'text', 'created'}
    else:
        assert Post.objects.get(pk=data['id']).author == user
        assert set(data) == {
            'id', 'text', 'author', 'image', 'group', 'pub_date'
        }


def test_comment_author_can_delete(user_client, post, comment_1_post):
    response = user_client.delete(
        f'/api/v1/posts/{post.pk}/comments/{comment_1_post.pk}/'
    )
    assert response.status_code == HTTPStatus.NO_CONTENT
    assert not Comment.objects.filter(pk=comment_1_post.pk).exists()


@pytest.mark.parametrize('method', ('put', 'patch', 'delete'))
def test_post_author_cannot_modify_another_users_comment(
    user_client, post, comment_2_post, method
):
    response = getattr(user_client, method)(
        f'/api/v1/posts/{post.pk}/comments/{comment_2_post.pk}/',
        {'text': 'Changed'},
    )
    assert response.status_code == HTTPStatus.FORBIDDEN
    comment_2_post.refresh_from_db()
    assert comment_2_post.text == 'Коммент 2'


@pytest.mark.parametrize('resource', ('posts', 'groups', 'comments'))
def test_invalid_token_is_rejected(post, resource):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION='Token invalid-token')
    url = f'/api/v1/{resource}/'
    if resource == 'comments':
        url = f'/api/v1/posts/{post.pk}/comments/'
    assert client.get(url).status_code == HTTPStatus.UNAUTHORIZED


def test_token_rejects_wrong_password(client, user):
    response = client.post(
        '/api/v1/api-token-auth/',
        {'username': user.username, 'password': 'incorrect-password'},
    )
    assert response.status_code == HTTPStatus.BAD_REQUEST
