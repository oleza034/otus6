import pytest
from api.json_placeholder import get_users, get_posts, get_comments, get_albums, get_photos


@pytest.mark.parametrize("user_id,status", [
    pytest.param(None, 200, id='all users'),
    pytest.param(1, 200, id='user with valid id'),
    pytest.param(100, 404, id='user with invalid id'),
])
def test_get_users(user_id, status):
    """Тестирование запроса GET users"""
    users = get_users(user_id, status=status)
    if status == 200:
        assert users, 'Получен пустой ответ от сервера'
        if user_id:
            assert users.id == user_id, f'Неверный ID пользователя = {users.id}. Ожидается {user_id}'
        else:
            assert (length := len(users)) == 10, f'Неверное количество пользователей ({length}) в ответе. Ожидается 10'
    else:
        assert not users, 'Получен непустой ответ в негативном сценарии'


@pytest.mark.parametrize('user_id, post_id, params_user_id, status', [
    pytest.param(None, None, None, 200, id='all posts'),
    pytest.param(None, 1, None, 200, id='valid post_id'),
    pytest.param(1, None, None, 200, id='valid user_id'),
    pytest.param(None, None, 1, 200, id='valid user_id (params)'),
    pytest.param(0, None, None, 200, id='invalid user_id'),
    pytest.param(None, 0, None, 404, id='invalid post_id'),
    pytest.param(None, None, 0, 200, id='invalid user_id (params)'),
])
def test_get_posts(user_id, post_id, params_user_id, status):
    """Тестирование запроса GET posts"""
    params = None if params_user_id is None else {'userId': params_user_id}
    posts = get_posts(post_id, user_id, params=params, status=status)
    u_id = user_id if user_id is not None else params_user_id
    if status == 200 and u_id in (None, 1):
        if post_id:
            assert posts.id == post_id, f'Неверный ID поста {posts.id}. Ожидается {post_id}'
        elif u_id:
            assert all(p.userId == u_id for p in posts), \
                f'Сервер вернул посты другого пользователя. Ожидается userId={u_id}'
        assert posts, 'Сервер вернул пустой ответ'
    else:
        assert not posts, 'Сервер вернул непустой ответ в негативном запросе'


@pytest.mark.parametrize('comment_id, post_id, params_post_id, status', [
    pytest.param(None, None, None, 200, id='all comments'),
    pytest.param(1, None, None, 200, id='valid comment_id'),
    pytest.param(None, 1, None, 200, id='valid post_id'),
    pytest.param(None, None, 1, 200, id='valid post_id (params)'),
    pytest.param(0, None, None, 404, id='invalid comment_id'),
    pytest.param(None, 0, None, 200, id='invalid post_id'),
    pytest.param(None, None, 0, 200, id='invalid post_id (params)'),
])
def test_get_comments(comment_id, post_id, params_post_id, status):
    """Тестирование запроса GET comments"""
    params = None if params_post_id is None else {'postId': params_post_id}
    comments = get_comments(comment_id, post_id, params=params, status=status)
    p_id = post_id if post_id is not None else params_post_id
    if status == 200 and p_id in (None, 1):
        if comment_id:
            assert comments.id == comment_id, (
                f'Неверный ID комментария {comments.id}. Ожидается {comment_id}')
        elif p_id:
            assert all(c.postId == p_id for c in comments), \
                f'Сервер вернул комментарии на другое сообщение. Ожидается postId={p_id}'
        assert comments, 'Сервер вернул пустой ответ'
    else:
        assert not comments, 'Сервер вернул непустой ответ в негативном запросе'


@pytest.mark.parametrize('user_id, album_id, params_user_id, status', [
    pytest.param(None, None, None, 200, id='all albums'),
    pytest.param(None, 1, None, 200, id='valid album_id'),
    pytest.param(1, None, None, 200, id='valid user_id'),
    pytest.param(None, None, 1, 200, id='valid user_id (params)'),
    pytest.param(0, None, None, 200, id='invalid user_id'),
    pytest.param(None, 0, None, 404, id='invalid album_id'),
    pytest.param(None, None, 0, 200, id='invalid user_id (params)'),
])
def test_get_albums(user_id, album_id, params_user_id, status):
    """Тестирование запроса GET albums"""
    params = None if params_user_id is None else {'userId': params_user_id}
    albums = get_albums(album_id, user_id, params=params, status=status)
    u_id = user_id if user_id is not None else params_user_id
    if status == 200 and u_id in (None, 1):
        if album_id:
            assert albums.id == album_id, f'Неверный ID альбома {albums.id}. Ожидается {album_id}'
        elif u_id:
            assert all(a.userId == u_id for a in albums), \
                f'Сервер вернул альбомы другого пользователя. Ожидается userId={u_id}'
        assert albums, 'Сервер вернул пустой ответ'
    else:
        assert not albums, 'Сервер вернул непустой ответ в негативном запросе'


@pytest.mark.parametrize('photo_id, album_id, params_album_id, status', [
    pytest.param(None, None, None, 200, id='all photos'),
    pytest.param(1, None, None, 200, id='valid photo_id'),
    pytest.param(None, 1, None, 200, id='valid album_id'),
    pytest.param(None, None, 1, 200, id='valid album_id (params)'),
    pytest.param(0, None, None, 404, id='invalid photo_id'),
    pytest.param(None, 0, None, 200, id='invalid album_id'),
    pytest.param(None, None, 0, 200, id='invalid album_id (params)'),
])
def test_get_photos(photo_id, album_id, params_album_id, status):
    """Тестирование запроса GET photos"""
    params = None if params_album_id is None else {'albumId': params_album_id}
    photos = get_photos(photo_id, album_id, params=params, status=status)
    a_id = album_id if album_id is not None else params_album_id
    if status == 200 and a_id in (None, 1):
        if photo_id:
            assert photos.id == photo_id, (
                f'Неверный ID фотографии {photos.id}. Ожидается {photo_id}')
        elif a_id:
            assert all(p.albumId == a_id for p in photos), \
                f'Сервер вернул фотографии из другого альбома. Ожидается albumId={a_id}'
        assert photos, 'Сервер вернул пустой ответ'
    else:
        assert not photos, 'Сервер вернул непустой ответ в негативном запросе'
