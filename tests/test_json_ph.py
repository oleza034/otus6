import allure
import json
import os
import pytest
from faker import Faker
from api.json_ph_api import request as req
from api.open_brewery_db import random_string, rand_float
from random import choice, randint
from main import OUTPUT_PATH, mkdir, create_logger

CACHED_FILE_NAME = 'json_ph.json'
faker = Faker('en_US')
Faker.seed(0)
logger = create_logger(__name__)


def get_result_from_file(file_name=CACHED_FILE_NAME):
    if file_name[0] == '/' or ':' in file_name:
        full_path = file_name
    else:
        full_path = os.path.join(OUTPUT_PATH, file_name)
    if not os.path.exists(full_path):
        return None
    try:
        with open(full_path) as f:
            result = f.read()
    except OSError:
        return None

    try:
        return json.loads(result)
    except json.decoder.JSONDecodeError:
        return None


def save_result_to_file(result: list[dict], file_name=CACHED_FILE_NAME):
    if file_name[0] == '/' or ':' in file_name:
        full_path = file_name
    else:
        full_path = os.path.join(OUTPUT_PATH, file_name)
    mkdir(os.path.dirname(full_path))
    try:
        with open(full_path, 'w') as f:
            json.dump(result, f, ensure_ascii=False)
    except OSError:
        pass


def get_old_result(path):
    request = path.split('/')[-1]
    if old_result := get_result_from_file():
        if request in old_result:
            return old_result[request]
    else:
        old_result = {}
    if result := req(request):
        save_result_to_file(old_result | {request: result})
    return result or []


def fake_value(request=None):
    global faker
    if request == 'posts':
        return {
            'userId': get_param('users', 'id', 'correct')[1]['id'],
            'title': faker.text(64).capitalize(),
            'body': faker.text(randint(256,512))
        }
    if request == 'comments':
        return {
            'postId': get_param('posts', 'id', 'correct')[1]['id'],
            'name': faker.name(),
            'email': faker.free_email(),
            'body': faker.text(randint(256,512))
        }
    if request == 'albums':
        return {
            'userId': get_param('users', 'id', 'correct')[1]['id'],
            'title': faker.text(randint(20, 50)).capitalize(),
        }
    if request == 'photos':
        img_id = random_string(1, no_words=True)[:6]
        return {
            'albumId': get_param('albums', 'id', 'correct')[1]['id'],
            'title': faker.text(randint(20, 50)).capitalize(),
            'url': f'https://via.placeholder.com/600/{img_id}',
            'thumbnailUrl': f'https://via.placeholder.com/150/{img_id}',
        }
    if request == 'todos':
        return {
            'userId': get_param('todos', 'id', 'correct')[1]['id'],
            'title': faker.text(randint(30, 50)).capitalize(),
            'completed': False,
        }
    if request == 'users':
        return {
            'name': faker.name(),
            'username': faker.user_name(),
            'email': faker.free_email(),
            'address': {
                'street': faker.street_name(),
                'suite': f'{choice(["Suite", "Apt."])} {randint(1, 999)}',
                'city': faker.city(),
                'zipcode': faker.zipcode_plus4(),
                'geo': {
                    'lat': '{:.4f}'.format(rand_float(-90, 90)),
                    'lng': '{:.4f}'.format(rand_float(-180, 180)),
                }
            },
            'phone': faker.phone_number(),
            'website': faker.url().split('://')[1].split('/')[0], # URL without protocol
            'company': {
                'name': faker.company(),
                'catchPhrase': faker.text(32).replace('\n', ' '),
                'bs': faker.text(32).replace('\n', ' '),
            }
        }
    raise ValueError(f'Unknown request: {request}')


def get_param(request: str, params: str | list | dict | None = None, expectation='correct') -> tuple[str, dict | None]:
    parent, get_id, original_request = None, False, request
    if '/id' in request:
        request = request.replace('/id', '')
        get_id = True
    if '/' in request and request.count('/') == 1:
        get_id = True
        parent, request = request.split('/')
    if isinstance(params, str):
        params = [params]
    if isinstance(params, (list, tuple)):
        params = {k: None for k in params}
    else:
        params = None
    if not (params or get_id) or expectation not in ['correct', 'wrong', 'fake', 'empty']:
        return original_request, None
    if expectation in ['wrong', 'fake', 'empty']:
        fake = expectation == 'fake'
        empty = expectation == 'empty'
        if get_id and not fake:
            id_ = ''  if empty else choice(['0', '-', '10000'])
            request = '/'.join([parent, id_, request] if parent else [request, id_])
        else:
            request = original_request
        if fake:
            params = {k: (fake_value(k) if v is None else v) for k, v in params.items()}
        elif empty:
            key = choice(list(params))
            params = {k: choice(('', None)) if k == key else v for k, v in params.items()}
        else:
            params = {
                k: randint(10000, 99999) if k[-2:] == 'Id' else random_string()
                for k in params} if params else None
        return request, params

    items = get_old_result(request)
    if items and isinstance(items, list):
        items = [i for i in items if not params or all(i.get(p) for p in params)]
        if items:
            item = choice(items)
            if get_id:
                key = f'{parent[:-1]}Id' if parent else None
                if value := item.get(key) if key else item.get('id'):
                    request = '/'.join([parent, f'{value}', request] if parent else [request, f'{value}'])
                else:
                    request = original_request
            return request, {k: item[k] for k in params} if params else None

    raise ValueError(f'Unable to get ID or params for request {original_request}')


def check_items(path, results, params=None):
    """Checks all items in results"""
    results = [results] if isinstance(results, dict) else results

    # 1. getting base = key with ID value in result and item_id = value in base key:
    # {parent request}/{ID}[/{child request}] For example:
    # /posts/1/comments means comments on the 1st post => base = 'postId'; item_id = 1; request = comments
    # /posts/1 means the post with id=1 => base = 'id'; item_id = 1; request = posts
    base, item_id = None, None
    if '/' in path:
        if path.count('/') > 1:
            base, item_id, path = path.split('/', 2)
            # transforming base into key. E.g. 'posts' -> 'postId'
            base = f'{base[:-1]}Id'
        else:
            path, item_id = path.split('/')
        item_id = int(item_id) if item_id.isdigit() else item_id

    wrong, length = [], len(results)
    # 2. checking results and collect all errors in wrong variable
    for i in range(length):
        result = results[i]
        # 2.1. checking ids by base + item_id
        if base:
            value = result.get(base)
            if base != 'id':
                # simply checking that result contains {base: item_id}
                if base not in result:
                    wrong.append(f'Missing {base} in {i}th result')
                elif value != item_id:
                    wrong.append(f'Wrong {base!r}: {value!r} != {item_id!r} in {i}th result')
            elif i == 0 and value != item_id:
                # checking {'id': item_id}
                wrong.append(f'Wrong ID value in {i}th result: {value!r} != {item_id!r}')
            elif i == 1:
                # i == 1 means the 2nd result. Bug {'id': item_id} must return the only result
                wrong.append(f'Found more than one item with for ID = {item_id!r}')
        for key, ref_value in params.items() if params else []:
            # 2.2. checking params if those were specified
            if ref_value is None:
                # empty ref_value means nothing to check
                continue
            if key not in result:
                wrong.append(f'Missing key {key!r} in {i}th result')
            else:
                value = result[key]
                if value != ref_value:
                    wrong.append(f'Wrong value of {key!r} in {i}th result: {value!r} != {ref_value!r}')

    return wrong


def perform_get_request(
        path: str,
        status: int,
        expectation: bool,
        params: str | list[str] | None = None,
):
    # add values to path and params.
    path, params = get_param(path, params, 'correct' if expectation else 'wrong')

    results = req(path, method='GET', params=params, status=status, empty=status == 404 or not expectation)
    logger.info(f'Got {len(results) if isinstance(results, list) else int(bool(results))} items')

    if bool(results) != expectation:
        msg = 'Получен ответ в негативном запросе' if results else 'Пустой ответ от сервера'
        pytest.fail(msg)

    if expectation:
        wrong = check_items(path, results, params=params)
        if wrong:
            logger.error(f'Error(s) in request {path} with {params=}:\n- {"\n- ".join(wrong)}')
            pytest.fail(f'Found {len(wrong)} errors in request {path}')
        else:
            logger.info('All checks passed')


def perform_update(path: str, items: str | list | dict | None, method='PUT', status=200, expectation=True):
    body = items if isinstance(items, list) else [items]
    if body and isinstance(body, list):
        path, body = get_param(path, body, 'correct' if expectation else 'empty')
    response = req(path, method=method, status=status, data=body)
    if not isinstance(response, dict):
        msg = f'Неверный тип ответа от запроса {method}: {response.__class__.__name__} (ожидается dict)'
        pytest.fail(msg)
    check = bool(response) and all(k in response and response[k] == v for k, v in body.items())
    if check != expectation:
        msg = 'Получен непустой ответ на негативный запрос' if check else 'Ответ не содержит переданные данные'
        logger.error(msg)
        pytest.fail(msg)
    return response


@allure.suite('{JSON} Placeholder')
@allure.title('Позитивные сценарии GET-запросов')
@pytest.mark.parametrize('path, params', [
    pytest.param('users', None, id='users'),
    pytest.param('users/id', None, id='user by ID'),
    pytest.param('users', 'name', id='users by name'),
    pytest.param('users', 'phone', id='users by phone'),
    pytest.param('posts', None, id='posts'),
    pytest.param('posts/id', None, id='post by ID'),
    pytest.param('users/posts', None, id='posts by user'),
    pytest.param('posts', 'title', id='post by title'),
    pytest.param('comments', None, id='comments'),
    pytest.param('comments/id', None, id='comments by ID'),
    pytest.param('posts/comments', None, id='comments on post'),
    pytest.param('comments', 'name', id='comments by name'),
    pytest.param('comments', 'email', id='comments by email'),
    pytest.param('photos', None, id='photos'),
    pytest.param('photos/id', None, id='photo by ID'),
    pytest.param('albums/photos', None, id='photos in album'),
    pytest.param('photos', 'title', id='photos by title'),
    pytest.param('photos', 'albumId', id='photos by album ID'),
    pytest.param('albums', None, id='albums'),
    pytest.param('albums/id', None, id='album by ID'),
    pytest.param('users/albums', None, id='albums by user'),
    pytest.param('albums', 'title', id='albums by title'),
    pytest.param('todos', None, id='todos'),
    pytest.param('todos/id', None, id='todo by ID'),
    pytest.param('users/todos', None, id='todos by user'),
    pytest.param('todos', 'title', id='todos by title'),
    pytest.param('todos', 'completed', id='todos by completed'),
])
def test_get_positive(path, params):
    perform_get_request(path, params=params, status=200, expectation=True)


@allure.suite('{JSON} Placeholder')
@allure.title('Негативные сценарии GET-запросов')
@pytest.mark.parametrize('path, params, status', [
    # pytest.param('users/id', None, 404, id='user by ID'),
    pytest.param('users', 'email', 200, id='users by name'),
    # pytest.param('users', 'website', 200, id='users by phone'),
    # pytest.param('posts/id', None, 404, id='post by ID'),
    # pytest.param('users/posts', None, 200, id='posts by user'),
    # pytest.param('posts', 'title', 200, id='post by title'),
    # pytest.param('comments/id', None, 404, id='comments by ID'),
    # pytest.param('posts/comments', None, 200, id='comments on post'),
    # pytest.param('comments', 'name', 200, id='comments by name'),
    # pytest.param('comments', 'email', 200, id='comments by email'),
    # pytest.param('photos/id', None, 404, id='photo by ID'),
    # pytest.param('albums/photos', None, 200, id='photos in album'),
    # pytest.param('photos', 'title', 200, id='photos by title'),
    # pytest.param('photos', 'albumId', 200, id='photos by album ID'),
    # pytest.param('albums/id', None, 404, id='album by ID'),
    # pytest.param('users/albums', None, 200, id='albums by user'),
    # pytest.param('albums', 'title', 200, id='albums by title'),
    # pytest.param('todos/id', None, 404, id='todo by ID'),
    # pytest.param('users/todos', None, 200, id='todos by user'),
    # pytest.param('todos', 'title', 200, id='todos by title'),
    # pytest.param('todos', 'completed', 200, id='todos by completed'),
])
def test_get_negative(path, params, status):
    perform_get_request(path, params=params, status=status, expectation=False)


@allure.suite('{JSON} Placeholder')
@allure.title('Сценарии POST-запросов')
@pytest.mark.parametrize('path, pop_field', [
    pytest.param('users', None, id='positive user creation'),
    pytest.param('todos', None, id='positive ToDo creation'),
    pytest.param('albums', None, id='positive album creation'),
    pytest.param('photos', None, id='positive photo creation'),
    pytest.param('posts', None, id='positive post creation'),
    pytest.param('comments', None, id='positive comment creation'),
    pytest.param('users', 'username', id='negative user creation'),
    pytest.param('todos', 'title', id='negative ToDo creation'),
    pytest.param('albums', 'title', id='negative album creation'),
    pytest.param('photos', 'url', id='negative photo creation'),
    pytest.param('posts', 'title', id='negative post creation'),
    pytest.param('comments', 'name', id='negative comment creation'),
])
def test_post(path, pop_field):
    data = fake_value(path)
    empty = bool(pop_field)
    if empty:
        data.pop(pop_field)
        logger.info(f'Negative test: send data with missing {pop_field!r}')
    response = req(path, method='POST', data=data, status=400 if empty else 201, empty=empty)
    assert bool(response) != empty, f'Получен {"не" if response else ""}пустой ответ от сервера'


@allure.suite('{JSON} Placeholder')
@allure.title('Сценарии PUT-запросов')
@pytest.mark.parametrize('path, items, status', [
    pytest.param('users/id', ['name'], 200, id='positive user PUT update'),
    pytest.param('posts/id', ['title'], 200, id='positive post PUT update'),
    pytest.param('comments/id', ['name'], 200, id='positive comment PUT update'),
    pytest.param('albums/id', ['title'], 200, id='positive album PUT update'),
    pytest.param('photos/id', ['url'], 200, id='positive photo PUT update'),
    pytest.param('todos/id', ['completed'], 200, id='positive todo PUT update'),
    pytest.param('users/id', ['username'], 404, id='negative user PUT update'),
    pytest.param('posts/id', ['title'], 404, id='negative post PUT update'),
    pytest.param('comments/id', ['name'], 404, id='negative comment PUT update'),
    pytest.param('albums/id', ['title'], 404, id='negative album PUT update'),
    pytest.param('photos/id', ['url'], 404, id='negative photo PUT update'),
    pytest.param('todos/id', ['completed'], 404, id='negative todo PUT update'),
])
def test_put(path, items, status):
    perform_update(path, items, status=status, expectation=status == 200)


@allure.suite('{JSON} Placeholder')
@allure.title('Сценарии PATCH-запросов')
@pytest.mark.parametrize('path, items, status', [
    pytest.param('users/id', ['name'], 200, id='positive user PATCH update'),
    pytest.param('posts/id', ['title'], 200, id='positive post PATCH update'),
    pytest.param('comments/id', ['name'], 200, id='positive comment PATCH update'),
    pytest.param('albums/id', ['title'], 200, id='positive album PATCH update'),
    pytest.param('photos/id', ['url'], 200, id='positive photo PATCH update'),
    pytest.param('todos/id', ['completed'], 200, id='positive todo PATCH update'),
    pytest.param('users/id', ['username'], 404, id='negative user PATCH update'),
    pytest.param('posts/id', ['title'], 404, id='negative post PATCH update'),
    pytest.param('comments/id', ['name'], 404, id='negative comment PATCH update'),
    pytest.param('albums/id', ['title'], 404, id='negative album PATCH update'),
    pytest.param('photos/id', ['url'], 404, id='negative photo PATCH update'),
    pytest.param('todos/id', ['completed'], 404, id='negative todo PATCH update'),
    pytest.param('users', 'name', 404, id='user PATCH without ID'),
    pytest.param('posts', 'title', 404, id='post PATCH without ID'),
    pytest.param('comments', 'name', 404, id='comment PATCH without ID'),
    pytest.param('albums', 'title', 404, id='album PATCH without ID'),
    pytest.param('photos', 'url', 404, id='photo PATCH without ID'),
    pytest.param('todos', 'completed', 404, id='todos PATCH without ID'),
])
def test_patch(path, items, status):
    perform_update(path, items, method='PATCH', status=status, expectation=status == 200)


@allure.suite('{JSON} Placeholder')
@allure.title('Сценарии POST-запросов')
@pytest.mark.parametrize('path, expectation', [
    pytest.param('users/id', True, id='Positive user deletion'),
    pytest.param('posts/id', True, id='Positive post deletion'),
    pytest.param('comments/id', True, id='Positive comment deletion'),
    pytest.param('albums/id', True, id='Positive album deletion'),
    pytest.param('photos/id', True, id='Positive photo deletion'),
    pytest.param('todos/id', True, id='Positive todo deletion'),
    pytest.param('users/id', False, id='Negative user deletion'),
    pytest.param('posts/id', False, id='Negative post deletion'),
    pytest.param('comments/id', False, id='Negative comment deletion'),
    pytest.param('albums/id', False, id='Negative album deletion'),
    pytest.param('photos/id', False, id='Negative photo deletion'),
    pytest.param('todo/id', False, id='Negative todo deletion'),
    pytest.param('users', False, id='User deletion without ID'),
    pytest.param('posts', False, id='Post deletion without ID'),
    pytest.param('comments', False, id='Comment deletion without ID'),
    pytest.param('albums', False, id='Album deletion without ID'),
    pytest.param('photos', False, id='Photo deletion without ID'),
    pytest.param('todo', False, id='Todo deletion without ID'),
])
def test_delete(path, expectation):
    exp, status = ('correct', 200) if expectation else ('wrong', 404)
    if '/' in path:
        path, _ = get_param(path, None, expectation=exp)
    result = req(path, 'DELETE', status=status)
    if bool(result) != expectation:
        pytest.fail(f'Получен {"не" if result else ""}пустой ответ от сервера')
