from api.open_brewery_db import get_single, list_breweries, random_brewery, search_breweries, metadata
from tests.common import fail, xfail, distance, chk_sort
from logging import getLogger
import pytest


logger = getLogger(__name__)


sample_items = [
    {
        'id': 'e432899b-7f58-455f-9c7b-9a6e2130a1e0', 'name': '10 Barrel Brewing Co', 'brewery_type': 'large',
        'address_1': '1411 NW Flanders St', 'city': 'Portland', 'state_province': 'Oregon', 'state': 'Oregon',
        'postal_code': '97209-2620', 'country': 'United States', 'longitude': -122.6855056, 'latitude': 45.5259786,
        'phone': '5032241700', 'website_url': 'http://www.10barrel.com', 'street': '1411 NW Flanders St'
    },
    {
        'id': '9aeccd09-8884-4f0e-93f4-c44dacd246aa', 'name': 'A Homestead Brew', 'brewery_type': 'micro',
        'address_1': '26685 486th Ave', 'city': 'Valley Springs', 'state_province': 'South Dakota',
        'postal_code': '57068-7309', 'country': 'United States', 'longitude': -96.49421923, 'latitude': 43.51733014,
        'phone': '6055535015', 'website_url': 'http://www.ahomesteadbrew.com', 'street': '26685 486th Ave',
        'state': 'South Dakota',
    }
]
sample_ids = [i['id'] for i in sample_items]


def check_field_presence(result: list[dict]):
    """Checks fields in result"""
    required_fields = ['id', 'name', 'brewery_type', 'city', 'state_province', 'postal_code', 'country', 'state']
    optional_fields = ['address_1', 'address_2', 'address_3', 'latitude', 'longitude', 'phone', 'website_url', 'street']
    missing_keys, wrong_keys = {}, {}
    for item in result:
        # check for missing keys
        if keys := [k for k in required_fields if k not in item]:
            for k in keys:
                missing_keys[k] = missing_keys.get(k, 0) + 1
        # check for wrong keys
        if keys := [k for k in item if k not in required_fields + optional_fields]:
            for k in keys:
                wrong_keys[k] = wrong_keys.get(k, 0) + 1
    if missing_keys or wrong_keys:
        for k, v in missing_keys.items():
            logger.error(f'Key {k!r} is missing in {v} results')
        for k, v in wrong_keys.items():
            logger.error(f'Wrong key {k!r} in {v} results')
        msg = []
        if missing_keys:
            msg = [f'Keys {", ".join(missing_keys)} missing in results']
        if wrong_keys:
            msg.append(f'Keys {", ".join(wrong_keys)} are not valid')
        fail(', '.join(msg))


def check_results(result: list[dict], params: dict[str, str | int | float], method='list'):
    """
    Проверка соответствия результатов параметрам поиска и сортировки
    """
    logger.debug(f'check_results({params=}) started...')
    fields = {'type': 'brewery_type', 'postal': 'postal_code'}
    msg = f'result = {type(result).__name__})'
    if isinstance(result, dict):
        msg = f'{msg[:-1]}[{", ".join(result.keys())}])'
    elif isinstance(result, list):
        msg = f'{msg[:-1]} of {len(result)})'
    logger.debug(msg)

    # Проверка параметров page + per_page
    if page := params.get('page'):
        logger.debug(f'checking {page=}')
        # берём другую страницу и проверяем, что результаты отличаются
        page1 = (page - 1) if page > 1 else (page + 1)
        params1 = params | {'page': page1}
        if method == 'search':
            result1 = search_breweries(params1)
        else:
            result1 = list_breweries(params1)

        ids = [r['id'] for r in result]
        ids1 = [r['id'] for r in result1]
        assert ids != ids1, f'Результаты на странице {page} и {page1} идентичны'
        params.pop('page')

    # Проверка параметров per_page и size
    if pp := params.get('per_page', params.get('size')):
        logger.debug(f'checking {pp=}')
        assert len(result) == pp, f'Неверное количество напитков в ответе {len(result)}. Ожидается {pp}'
        params.pop('per_page' if 'per_page' in params else 'size')

    # Остальные параметры
    logger.debug('other checks...')
    # Проверка сортировки по расстоянию
    if 'by_dist' in params:
        # Предыдущий (нулевой) результат
        x0 = params.pop('by_dist')
        x1 = f'{result[0].get("latitude")},{result[0].get("longitude")}'

        # Проверка, что следующее расстояние (x2) >= предыдущего (x1)
        for i in range(1, len(result)):
            r = result[i]
            x2 = f'{r.get("latitude", "Не указана")},{r.get("longitude", "Не указана")}'
            d0 = distance(x1, x0)
            d1 = distance(x2, x0)
            if d0 is None or d1 is None:
                fail(f'Ошибка в {i}-м результате: не указаны или неверные координаты (latitude, longitude): {x2}')
            if d0 > d1:
                logger.info(f'coordinate[{i}]={x2}; coordinate[{i-1}]={x1}; base_coordinate={x0}')
                fail(f'Точка {i} находится ближе к базовой, чем {i-1}; удалённость {d1} < {d0}')
            x1 = x2

    # Сортировка результата по другим критериям, не by_dist
    elif sort := params.get('sort'):
        # Преобразуем параметр sort в набор ключей(полей) и проверяем сортировку
        if err := chk_sort(result, sort, fields):
            xfail(err, 'BUG-1')
        params.pop('sort')

    # Проверка поиска по ID
    if 'by_ids' in params:
        ids = params.pop('by_ids').split(',')
        for i in range(len(result)):
            r_id = result[i]['id']
            assert r_id in ids, f'Неверное значение ID в {i}-м результате: {r_id}'
        assert len(result) == len(ids), f'Неверное количество результатов в выдаче. Ожидается {len(ids)}'

    # checks for by_<key> params
    for k, v in params.items():
        if k[:3] != 'by_' and k != 'query':
            continue
        # getting field name (with removed "by_")
        key = 'name' if k == 'query' else fields.get(k[3:], k[3:])
        for i in range(len(result)):
            r = result[i]
            # compare next result to previous. Check the search criteria is in result
            # 1. k in r: key must be present in result
            # 2. v.lower() - search criteria; r[k].lower() - value in result
            assert key in r, f'Значение {key!r} отсутствует в {i}-м результате'
            if v.lower() not in r[key].lower():
                fail(f'Неверное значение атрибута {key!r} в {i}-м результате: {r[key]!r}, '
                     f'ожидается {v!r}')


@pytest.mark.parametrize('item', sample_items, ids=['sample1', 'sample2'])
def test_single(item: dict[str, str | float | None]) -> None:
    """Single brewery by its ID"""
    # getting item by ID
    result = get_single(item['id'])

    if not result:
        fail('Получен пустой ответ от сервера')

    # checking that result is correct
    if keys := [k for k, v in item.items() if result.get(k) != v]:
        fail('Неверные значения в параметрах: ' + ', '.join(keys))

    check_field_presence([result])


def test_single_negative():
    """Single brewery with wrong UUID"""
    assert not get_single('null', 404), 'Получен результат в негативном запросе'


@pytest.mark.parametrize('params', [
    pytest.param({}, id='no params'),
    pytest.param({'per_page': 5}, id='per_page'),
    pytest.param({'per_page': 5, 'page': 2}, id='page'),
    pytest.param({'sort': 'type:desc,name:asc'}, id='sort'),
    pytest.param({'by_country': 'United States'}, id='by_country'),
    pytest.param({'by_state': 'California'}, id='by_state'),
    pytest.param({'by_city': 'San Diego'}, id='by_city'),
    pytest.param({'by_postal': '97209'}, id='by_postal'),
    pytest.param({'by_dist': '45.586082,-122.591478'}, id='by_dist'), # Portland, OR
    pytest.param({'by_ids': ','.join(sample_ids)}, id='by_ids'),
    pytest.param({'by_name': 'draft'}, id='by_name'),
    pytest.param({'by_type': 'bar'}, id='by_type'),
])
def test_list_breweries(params: dict[str, str | int | None]):
    """Test list_breweries"""
    result = list_breweries(params)

    if params:
        check_results(result, params=params)
    else:
        check_field_presence(result)


@pytest.mark.parametrize('params', [
    pytest.param({'by_ids': ['123', '1234-3235-9999']}, id='wrong ids'),
    pytest.param({'by_postal': 'wrong'}, id='wrong postal'),
    pytest.param({'by_type': 'cool'}, id='wrong type'),
    pytest.param({'sort': 'cantri'}, id='wrong sorting key'),
])
def test_list_breweries_negative(params):
    """Test list_breweries with wrong params"""
    result = list_breweries(params)
    if isinstance(result, list):
        if params.get('sort') and result:
            pytest.xfail(f'BUG-5 Сервер не выдаёт ошибку при сортировке по параметру sort={params["sort"]}')
        assert not result, 'Получен непустой ответ в негативном запросе'
    else:
        assert isinstance(result, dict), f'Неверный тип ответа {result.__class__.__name__}. Ожидается dict'
        assert result.get('message'), 'Отсутствует сообщение message'


@pytest.mark.parametrize('params', [
    pytest.param({}, id='no params'),
    pytest.param({'size': 1}, id='size=1'),
    pytest.param({'size': 23}, id='size=23'),
    pytest.param({'size': 50}, id='size=50'),
])
def test_random_brewery(params: dict[str, str | int | None]):
    """Test random_brewery"""
    result = random_brewery(params)

    if not params:
        check_field_presence(result)
        assert len(result) == 1, f'The number of results {len(result)} is not equal to default size = 1'
    else:
        check_results(result, params=params)


@pytest.mark.parametrize('size,msg', [
    (-1, 'The size field must be at least 1.'),
    ('a', 'The size field must be an integer.')])
def test_random_negative(size, msg):
    """Test random_brewery with negative size"""
    result = random_brewery({'size': size}, 400)

    assert isinstance(result, dict), f'Неверный ответ от сервера: {type(result).__name__}. Ожидается dict'

    message = result.get('size')
    assert message, 'Отсутствует или пустое сообщение об ошибке'
    assert msg in message, f'Неверное сообщение об ошибке: {message}'


@pytest.mark.parametrize('query', ['development', 'fine'])
@pytest.mark.parametrize('params', [
    pytest.param({}, id='no paging'),
    pytest.param({'per_page': 1, 'page': 1}, id='1 result'),
    pytest.param({'per_page': 200}, id='200 results'),
    pytest.param({'page': 3}, id='page 3'),
])
def test_search_breweries(query: str, params: dict[str, int]):
    """Test search_breweries"""
    params = {'query': query} | params
    result = search_breweries(params)

    # manually checking results per page and page, because there are known bugs
    pp = params.get('per_page', 50)
    msg = ''
    try:
        assert result, 'Сервер вернул пустой результат'
        try:
            assert len(result) == pp
        except AssertionError:
            msg = f'Число результатов на странице {len(result)} отличается от ожидаемого {pp}', 'BUG-2'
    except AssertionError:
        if params.get('page') != 1:
            msg = 'При указании параметра page возвращается пустой ответ', 'BUG-3'
        else:
            raise

    check_results(result, params={'query': query}, method='search')

    if msg:
        xfail(*msg)


@pytest.mark.parametrize('params, expected', [
    pytest.param({'by_city': 'Valley_Springs'},
                 {'by_state': {'South Dakota': 1}, 'by_type': {'micro': 1}},
                 id='by_city=Valley_Springs'),
    pytest.param({'by_country': 'United States'},
                 {'by_state': '*','by_type': '*'},
                 id='by_country=United States'),
    pytest.param({'by_dist': '29.415781,-98.477692', 'per_page': 1},
                 {'by_state': {'Texas': 1}, 'by_type': '*'},
                 id='by_dist=San Antonio'),
    pytest.param({'by_ids': ','.join(sample_ids)},
                  {'by_state': {'Oregon': 1, 'South Dakota': 1},
                   'by_type': {'micro': 1, 'large': 1}},
                  id='by sample IDs'),
    pytest.param({'by_name': 'Museum'},
                 {'by_state': {'Pennsylvania': 1}, 'by_type': {'planning': 1}},
                 id='by_name=Museum'),
    pytest.param({'by_state': 'Texas'},
                 {'by_state': {'Texas': '*'}, 'by_type': '*'},
                 id='by_state=Texas'),
    pytest.param({'by_state': 'asdf'}, {'total': 0},
                 id='wrong state'),
    pytest.param({'by_postal': '49097'},
                 {'by_state': {'Michigan': '*'}, 'by_type': '*'},
                 id='by_postal=49097'),
    pytest.param({'by_postal': 'asdf'}, {'total': 0},
                 id='wrong postal'),
    pytest.param({'by_type': 'micro'},
                 {'by_state': '*', 'by_type': {'micro': '*'}},
                 id='by_type=micro'),
])
def test_meta(params: dict[str, str], expected: dict[str, str | dict]):
    """
    Test metadata
    :param params: отправляемые параметры в запросе
    :param expected: Ожидаемые значения в ответе. "*" - любое значение
    """
    result = metadata(params)

    # перебираем ожидаемые значения
    for k, v in expected.items():
        assert k in result, f'В ответе отсутствует ключ {k!r}'
        if v == '*':
            # * = любое значение. Мы проверили, что параметр присутствует и этого достаточно
            continue
        value = result[k]
        if not isinstance(v, dict):
            # Проверяем, что фактическое значение value соответствует ожидаемому v
            assert value == v, f'Неверное значение {k}={value!r}. Ожидается {v!r}'
            continue
        for k1, v1 in v.items():
            # Проверка дочерних значений - аналогично значениям верхнего уровня
            assert k1 in value, f'Отсутствует параметр {k1!r} внутри {k!r}'
            if v1 == '*':
                # * = любое значение. Мы проверили, что параметр присутствует и этого достаточно
                continue
            try:
                # Проверяем, что фактическое значение value[k1] соответствует ожидаемому v1,
                assert value[k1] == v1, f'Значение {k}: {k1}={value[k1]!r} отличается от {v1!r}'
            except AssertionError:
                # Учитываем известный баг, что параметр per_page не работает в запросах Metadata
                if 'per_page' in params:
                    xfail('Не работает параметр per_page в запросах Metadata', 'BUG-4')
                raise
