import allure
import pytest
from api.dog_api import all_breeds, by_breed, sub_breed, random_breed, random_image
from random import choice
from main import unique, create_logger
from pydantic import AnyHttpUrl

logger = create_logger(__name__)


def get_breed(breed=None):
    """Returns breed, its sub-breeds and expected status_code"""
    global breeds

    if not breeds:
        breeds = all_breeds()
    if breeds:
        if breed in ['with submodels', 'no submodels']:
            has_submodels = breed == 'with submodels'
            key = choice([k for k, v in breeds.items() if bool(v) == has_submodels])
        elif breed == 'no breed':
            return '', [], 404
        elif breed == 'wrong breed':
            return breed, [], 404
        elif breed in breeds:
            key = breed
        else:
            key = choice(list(breeds.keys()))
        return key, breeds[key], 200
    raise ValueError('No breeds found')


breeds = None


def find_items(items1, items2):
    """Search for all breeds and sub-breeds from items1 within items2 and returns missing ones"""
    result = []
    for item1 in items1:
        breed1, sub1 = (item1[0], '') if len(item1) == 1 else (item1[0], '-'.join(item1[1:]))
        found = False
        for item2 in items2:
            breed2, sub2 = (item2[0], '') if len(item2) == 1 else (item2[0], '-'.join(item2[1:]))
            if breed1 in breed2 and (sub1 and sub2 and sub1 in sub2 or not sub1):
                found = True
                break
        if not found:
            result.append(f'{breed1}-{sub1}')
    return result


def check_in_url_breeds(result: str | list[str], breed, sub_models):
    items = [(breed, sm) for sm in sub_models] if sub_models else [(breed, '')]
    if isinstance(result, (str, AnyHttpUrl)):
        result_items = [str(result).split('/')[4].split('-')]
    else:
        result_items = unique([r.split('/')[4].split('-') for r in result])
    missing, wrong = find_items(items, result_items), find_items(result_items, items)

    if missing:
        # cannot fail here because of result limit per page
        logger.info('Отсутствуют модели: ' + (', '.join(missing)))
    if wrong:
        logger.error(f'Породы, не соответствующие запросу {breed}:', ', '.join(wrong))
        pytest.fail(f'Ответ от сервера не соответствует запросу {breed}')


@allure.suite('Dog API')
@allure.description('Список всех пород (List all breeds)')
def test_all_breeds():
    """Tests for all_breeds request"""
    result = all_breeds()
    assert result


@allure.suite('Dog API')
@allure.title('Фото разных пород (By breed)')
@pytest.mark.parametrize('breed', ['with submodels', 'no submodels', 'wrong breed', 'no breed'])
def test_by_breed(breed: str):
    """tests for by_breed request"""
    breed, sub_models, exp_status = get_breed(breed)

    result = by_breed(breed, expected_status=exp_status)
    assert result, 'Сервер вернул пустой список фотографий'

    if exp_status == 200:
        # make sure all items are found and there is nothing wrong in response
        check_in_url_breeds(result, breed, sub_models)


@allure.suite('Dog API')
@allure.title('Список дочерних пород (By sub-breed)')
@pytest.mark.parametrize('breed', ['with submodels', 'no submodels', 'wrong breed', 'no breed'])
def test_sub_breed(breed):
    """tests for sub_breed request"""
    breed, sub_models, exp_status = get_breed(breed)

    result = sub_breed(breed, expected_status=exp_status)
    if sub_models or exp_status != 200:
        assert result, 'Сервер вернул пустой ответ'
    else:
        assert not result, ''

    if exp_status == 200:
        logger.info(f'Ожидаемый список дочерних пород: {", ".join(sub_models)}')
        logger.info(f'Полученный список дочерних пород: {", ".join(result)}')
        assert result == sub_models, f'Неверный список дочерних пород для {breed}'


@allure.suite('Dog API')
@allure.title('Фото породы (Browse breed list)')
@pytest.mark.parametrize('breed', ['with submodels', 'no submodels', 'wrong breed', 'no breed'])
def test_random_breed(breed: str):
    """tests for random_breed request"""
    breed, sub_models, exp_status = get_breed(breed)

    result = random_breed(breed, expected_status=exp_status)

    if exp_status == 200:
        # make sure all items are found and there is nothing wrong in response
        check_in_url_breeds(result, breed, sub_models)


@allure.suite('Dog API')
@allure.title('Случайные фото (Random image)')
def test_random_image():
    """tests for random_image request"""
    result = random_image()

    assert result, f'Сервер вернул пустой ответ'

    result = str(result)
    breed = result.split('/')[4].split('-')[0].split('-')[0]
    breed, sub_models, _ = get_breed(breed)
    check_in_url_breeds(result, breed, sub_models)
