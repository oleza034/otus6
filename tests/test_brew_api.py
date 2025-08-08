import allure
import pytest
from api.open_brewery_db import (get, get_params, filter_params, random_uuid, old_response, is_uuid, random_string,
                                 text_fields)
from random import randint, choice
from math import sqrt
from main import unique, create_logger
import json
import re


logger = create_logger(__name__)


def choices(items: list, num=2):
    if not items:
        return None
    items = unique(items)
    if num >= len(items):
        return items

    selected_idx, available_idx = [], list(range(len(items)))
    for _ in range(num):
        selected_idx.append(available_idx.pop(randint(0, len(available_idx) - 1)))
    return [items[i] for i in selected_idx] if num > 1 else items[selected_idx[0]]


def get_ids(num=1, valid=True):
    if not valid:
        return [random_uuid() for _ in range(num)] if num > 1 else random_uuid()

    responses = [r['id'] for r in old_response()]
    return choices(responses, num)


def get_unique(*keys) -> dict | None:
    """
    Reads old response and returns random combination of key values.
    For example, get_unique('brewery_type', 'country') -> {'brewery_type': 'micro', 'country': 'United States'}
    """
    cache = old_response()
    items = [{k: c[k] for k in keys} for c in cache if all(c.get(k) for k in keys)]
    if items:
        return choice(items)
    return None


def get_search(words_num=1, valid=True, parts=False, start=False):
    """reads old_response and gets data for text search"""
    def part(value):
        length = len(value)
        if length < 6:
            return None if length < 5 else value
        min_length = 5 if length < 10 else min(length // 2, 8)
        max_length = length - 1 if length < 7 else randint(min_length, min(length - 1, min_length + 7))
        part_length = min_length if min_length == max_length else randint(min_length, max_length)
        offset = 0 if start else randint(1, length - part_length)
        return value[offset:offset + part_length]

    if not valid:
        logger.info('get_search: selected random string')
        return random_string(words_num, no_words=True), None

    search_fields = ['name', 'brewery_type', 'country', 'state_province', 'city']
    response = choice(old_response())
    response = {k: v for k, v in response.items()}
    words = []
    for field in search_fields:
        if value := response.get(field):
            for word in re.split('\W+', value.lower().replace('_', ' ')):
                if len(word) > 5 and word not in words and word[0] in 'abcdefghijklmnopqrstuvwxyz':
                    words.append(word)
    if parts:
        result = ' '.join(choices([part(word) for word in words], num=words_num))
    else:
        result = ' '.join(choices(words, num=words_num))
    error = None
    if not start and parts:
        error = f'ISSUE-1: Brewery with ID={response["id"]} not found by query="%s"' % result
    return result, error


def check_search(result: dict, search: str | list):
    words = search.split(' ') if isinstance(search, str) else search
    # not_found_words = []
    found = False
    for word in words:
        found = False
        word = word[:-1] if word[-1] in 's.' else word
        for field in text_fields + ['id']:
            if value := result.get(field):
                if word in value.lower():
                    found = True
                    break
        # if not found:
        #     not_found_words.append(word)
        if found:
            break
    if not found:
        logger.debug(f'Error in result:', json.dumps(result, ensure_ascii=False, indent=2), sep='\n')
        msg = f'отсутствуют все слова: {", ".join(words)}' if len(words) > 1 \
            else f'отсутствует слово {words[0]}'
        pytest.fail(f'Ошибка проверки результатов поиска: {msg}')


def check_result(response: list | dict, expected: dict):
    def add_error(message, index):
        nonlocal errors
        if message in errors:
            errors[message].append(index)
        else:
            errors[message] = [index]

    def check_value(value, ref_value):
        if value == ref_value:
            return True
        if isinstance(value, str) and isinstance(ref_value, str) and ref_value in value:
            return True
        return False

    def check_ids(items: list | dict, ref_items: list | str):
        if isinstance(items, (str, dict)):
            items = [items]
        if isinstance(items, list):
            items = [item['id'] if isinstance(item, dict) else item for item in items
                     if isinstance(item, dict) and 'id' in item or is_uuid(item)]
        if isinstance(ref_items, str):
            ref_items = ref_items.split(',')

        if not ((len_ok := len(items) == len(ref_items)) and all(item in ref_items for item in items)):
            msg = f'wrong IDs' if len_ok else f'{len(items)} IDs but expected {len(ref_items)}'
            pytest.fail(f'Error checking IDs in response: found {msg}')

    def get_distance(point1: tuple[float, float], point2: tuple[float, float]):
        if not all(isinstance(point, tuple) and len(point) == 2 for point in [point1, point2]):
            return None
        dx, dy = abs(point2[0] - point1[0]), abs(point2[1] - point1[1])
        return sqrt(dx**2 + dy**2)

    def check_sorting_option(prev_value, next_value, direction):
        # 1. convert coordinates (latitude, longitude) tuples into distances
        if all(isinstance(v, (list, tuple)) and len(v) == 2 for v in [next_value, prev_value, direction]):
            # assuming direction is tuple of float: (latitude, longitude)
            if all(isinstance(v, float) for v in next_value):
                next_value = get_distance(next_value, direction)
            else:
                next_value = None
            if all(isinstance(v, float) for v in prev_value):
                prev_value = get_distance(prev_value, direction)
            else:
                prev_value = None
            # change direction that was coordinate into sorting direction
            direction = 'asc'

        # 2. check values
        if next_value == prev_value:
            return 'equal'
        if next_value is None:
            return True
        if isinstance(next_value, str) and isinstance(prev_value, str):
            return (next_value > prev_value) is (direction in ['', 'asc'])
        if all(isinstance(v, (int, float)) for v in [next_value, prev_value]):
            return (next_value > prev_value) is (direction in ['', 'asc'])
        return False

    results = [response] if isinstance(response, dict) else response
    errors, last_result = {}, []
    filter_options = {k: v for k, v in expected.items() if k in filter_params}
    if sort := expected.get('sort'):
        # convert sort param into keys and directions
        items = {item.split(':')[0]: item.split(':')[1] if ':' in item else 'asc' for item in sort.split(',')}
        sorting_keys, direction = list(items.keys()), list(items.values())
    else:
        sorting_keys, direction = None, None
    coordinate, search = [expected.get(k) for k in ['by_dist', 'query']]

    # check IDs if required
    if ids := expected.pop('id') if 'id' in expected else None:
        check_ids(results, ids)

    if per_page := expected.get('per_page', expected.get('size')):
        length = len(response) if isinstance(response, list) else -1
        if per_page > 0 and length != per_page:
            pytest.fail(f'Число результатов на странице {length} отличается заданного числа {per_page}')
        if length == -1:
            msgs = 'per_page' if 'per_page' in expected else 'size', response.__class__.__name__
            pytest.fail('Указан параметр %s, а получен результат %s' % msgs)
        expected = {k: v for k, v in expected.items() if k not in ['per_page', 'size', 'page']}

    xfail_msg = None
    for i in range(len(results)) if expected else []:
        checked = False
        result = results[i]
        if not isinstance(result, dict):
            add_error(f'Неверный тип результата: {result.__class__.__name__}. Ожидается dict', i)
        for key, value in filter_options.items():
            checked = True
            value1 = result.get(key)
            # 1. check that key is shown in result
            if key not in result and value:
                add_error(f'Отсутствует ключ {key}', i)
            # 2. check that value is correct
            elif not check_value(value, value1):
                add_error(f'Неверное значение ключа {key!r}', i)
        if search:
            check_search(result, search)
            checked = True
        values = [result.get(k) for k in sorting_keys] if sorting_keys else []
        if coordinate:
            values.append([result.get(k) for k in ['latitude', 'longitude']])
        if values:
            checked = True
            # 2. check simple sorting params. Mind that 'by_dist' consumes latitude + longitude
            if not last_result:
                last_result = values
                continue
            # assuming 'NULLS LAST' option applied
            for j in range(len(values)):
                prev_value, next_value, sorting_direction = last_result[j], values[j], direction[j]
                # checking sorting: if first keys equal, compare next keys, otherwise stop checking
                if (check := check_sorting_option(prev_value, next_value, sorting_direction)) == 'equal':
                    continue
                if not check:
                    key = sorting_keys[j]
                    msg = f'key {key!r} values: [{i-1}={prev_value!r}, {i}={next_value!r}] ' \
                          f'are not sorted {sorting_direction}'
                    if key == 'state':
                        xfail_msg = f'ISSUE-1: {msg}'
                        continue
                    pytest.fail()
                break
            last_result = values
        if not checked:
            pytest.fail(f'Value {i} has not been checked')

    if xfail_msg:
        pytest.xfail(xfail_msg)


def check_meta(response: dict, expected: dict):
    assert response, 'Пустой ответ от сервера'
    for key, ref_value in expected.items():
        if values := response.get(key):
            if wrong := [v for v in values if ref_value not in v]:
                pytest.fail(f'Фильтр {key}={ref_value} вернул неверные результаты: {", ".join(wrong)}')
            continue
        if key not in ['by_type', 'by_state']:
            # Response only contains by_state + by_type
            continue
        pytest.fail(f'Значение {key}={ref_value} не найдено в ответе от сервера')


@allure.suite('Open Brewery DB')
@allure.title('Сценарии GET-запросов')
@pytest.mark.parametrize('path, keys, status, expected', [
        pytest.param(
            '', None, 200, True,
            id='all brewery'),
        pytest.param(
            f'/{get_ids()}', None, 200, True,
            id='brew by id'),
        pytest.param(
            f'/{get_ids(1, False)}', None, 404, False,
            id='missing uuid'),
        pytest.param(
            '/not_a_uuid4', None, 404, False,
            id='invalid uuid'),
        pytest.param(
            '', {'name': 'Barrel', 'brewery_type': 'micro'}, 200, True,
            id='by name+type'),
        pytest.param(
            '', {'city': 'Mariposa', 'country': 'States', 'state': 'California'}, 200, True,
            id='by country+state+city'),
        pytest.param(
            '', {'id': get_ids(5)}, 200, True,
            id='by ids'),
        pytest.param(
            '', {'sort': 'country:desc,state_province,city:asc'}, 200, True,
            id='sort by country+state+city'),
        pytest.param(
            '', {'sort': 'street,address_1,address_2,address_3'}, 200, True,
            id='sort by street+address_1,address_2,address_3'),
        pytest.param(
            '', {'city': 'student result'}, 200, False,
            id='wrong filter'),
        pytest.param(
            '', {'page': 1, 'per_page': randint(1, 200)}, 200, True,
            id='page+per_page'),
        pytest.param(
            '', {'page': 'true', 'per_page': 20}, 422, True,
            id='wrong page'),
        pytest.param(
            '', {'page': 999, 'per_page': 200}, 200, False,
            id='large page'),
        pytest.param(
            '/random', None, 200, True,
            id='random brewery'),
        pytest.param(
            '/random', {'size': randint(2, 50)}, 200, True,
            id='random with size'),
        pytest.param(
            '/random', {'size': 51}, 400, True,
            id='random with oversize'),
        pytest.param(
            '/search', None, 422, True,
            id='search with no query',
        ),
        pytest.param(
            '/search', {'query': 'correct word'}, 200, True,
            id='search by single word'
        ),
        pytest.param(
            '/search', {'query': 'partial words'}, 200, True,
            id='search by partial words'
        ),
        pytest.param(
            '/autocomplete', {'query': 'autocomplete'}, 200, True,
            id='autocomplete'
        ),
        pytest.param(
            '/autocomplete', {'query': 'autocomplete wrong'}, 200, False,
            id='invalid autocomplete'
        ),
        pytest.param(
            '/autocomplete', None, 422, False,
            id='autocomplete without query'
        ),
        pytest.param(
            '/meta', None, 200, True,
            id='metadata'
        ),
        pytest.param(
            '/meta', get_unique('country'), 200, True,
            id='meta by country'
        ),
        pytest.param(
            '/meta', get_unique('brewery_type'), 200, True,
            id='meta by type'
        ),
        pytest.param(
            '/meta', get_unique('brewery_type', 'country', 'state'), 200, True,
            id='meta by type + country + state'
        )
    ]
)
def test_brew(path: str, keys: None | dict, status: int, expected: bool):
    error, validate_flag = None, True
    if isinstance(keys, dict) and (search := keys.get('query')):
        # there are errors in search that some search keys are not found.
        validate_flag = False
        search, error = get_search(
            3 if 'words' in search else 1,
            valid='wrong' not in search,
            parts='partial' in search or 'autocomplete' in search,
            start='autocomplete' in search)
        keys['query'] = search

    params = get_params(keys)
    if path == '/meta':
        keys = params

    result = get(path, expected_status=status, params=get_params(keys), validate=validate_flag)
    if status >= 400:
        key = 'size' if path.startswith('/random') else 'message'
        if not (isinstance(result, dict) and result.get(key)):
            pytest.fail(f'Не получено сообщение об ошибке')
    elif bool(result) != expected:
        logger.debug(f'response = {result!r}')
        if error:
            pytest.xfail(error)
        if result:
            msg = 'Получен непустой результат при негативном поиске'
        else:
            msg = 'Поиск вернул пустой результат с позитивными данными'
        logger.error(msg)
        pytest.fail(msg)
    elif expected and keys:
        if path == '/meta':
            check_meta(result, keys)
        else:
            check_result(result, keys)
