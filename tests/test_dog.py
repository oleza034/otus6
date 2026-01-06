import pytest
from api.dog_api import list_breeds, random_image, by_breed, by_breed_random, by_sub_breed, by_sub_breed_random
from tests.common import xfail


def is_url(value):
    if isinstance(value, str):
        return value.startswith('https://') and '.' in value
    if isinstance(value, list):
        return all([is_url(v) for v in value])
    return False


def chk_breed(response: str | list, breed: str, sub_breed=None, status=200):
    """Проверка, что в ответе response содержится порода, указанная в поиске (breed, sub_breed)"""
    if not (breed and status == 200):
        # Негативные запросы и запросы без породы не проверяем
        return None
    if isinstance(response, str):
        # Если ответ - строка, она должна содержать породу и дочернюю породу, если они указаны
        assert breed in response, f'Ответ от сервера {response} не содержит искомую породу {breed}'
        if sub_breed:
            assert sub_breed in response, (f'Ответ от сервера {response} '
                                           f'не содержит разновидность породы {breed} {sub_breed}')
    elif isinstance(response, list):
        # Если ответ - список, проверяем каждую строку внутри него
        for r in response:
            chk_breed(r, breed, sub_breed=sub_breed, status=status)
    return None


def base_check(result, expected_type='list', count=None):
    """Базовая проверка ответа сервера"""
    # Проверяем, что ответ непустой
    assert result, 'Получен пустой ответ от сервера'
    # Тип ответа должен соответствовать ожидаемому
    assert (t := type(result).__name__) == expected_type, \
        f'Неверный тип ответа от сервера {t}. Ожидается {expected_type}'
    if expected_type in ('list', 'str'):
        # Дополнительные проверки: ответ должен содержать ссылку на картинку
        assert is_url(result), 'Ответ от сервера не содержит ссылку на изображение породы'
        # Проверка соответствия числа ответов ожидаемому
        if isinstance(result, list) and count and isinstance(count, int):
            length = len(result)
            assert length == count, f'Неверное число ответов от сервера {length}. Ожидается {count}'

    return result


def test_list_breeds():
    """Тестирование метода list_breeds"""
    result = list_breeds()
    base_check(result, expected_type='dict')


@pytest.mark.parametrize('count', [
    pytest.param(None, id='random image'),
    pytest.param(30, id='30 images'),
    pytest.param(50, id='50 images'),
    pytest.param(51, id='51 images (must be error)'),
])
def test_random_image(count):
    """Тестирование методов random_image"""
    result = random_image(count=count)
    expected_type = 'list' if count else 'str'
    base_check(result, expected_type=expected_type)
    if count:
        length = len(result)
        if 50 < count == length:
            xfail('Сервер выдаёт больше максимально заявленного количества записей', 'BUG-6')
        elif count <= 50:
            assert length == count, f'Неверное число ответов от сервера {length}. Ожидается {count}'


@pytest.mark.parametrize('breed, count', [
    pytest.param('terrier', None, id='terrier (full list)'),
    pytest.param('retriever', 'random', id='retriever (random image)'),
    pytest.param('poodle', 1, id='1 poodle image'),
    pytest.param('mastiff', 30, id='30 mastiff images'),
    pytest.param('bulldog', 50, id='50 bulldog images'),
    pytest.param('hound', 51, id='51 hound images'),
])
def test_by_breed(breed, count):
    """Тестирование методов by_breed + by_breed_random"""
    # Методы by_breed и by_breed_random похожие. Поэтому написал один тест сразу на оба метода
    if count: # Вызываем метод by_breed_random с параметром count
        result = by_breed_random(breed, count=count if isinstance(count, int) else None)
    else: # Вызываем метод by_breed
        result = by_breed(breed)
    base_check(result, expected_type='str' if count == 'random' else 'list', count=count)
    chk_breed(result, breed=breed)


@pytest.mark.parametrize('breed, sub_breed, count', [
    pytest.param('terrier', 'american', None, id='american terrier (full list)'),
    pytest.param('retriever', 'golden', 'random', id='golden retriever (random image)'),
    pytest.param('poodle', 'standard', 1, id='1 standard poodle image'),
    pytest.param('mastiff', 'bull', 30, id='30 bull mastiff images'),
    pytest.param('bulldog', 'french', 50, id='50 french bulldog images'),
    pytest.param('hound', 'afghan', 51, id='51 afgan hound images'),
])
def test_by_sub_breed(breed, sub_breed, count):
    """Тестирование методов by_sub_breed + by_sub_breed_random"""
    if count:
        result = by_sub_breed_random(breed, sub_breed, count=count if isinstance(count, int) else None)
    else:
        result = by_sub_breed(breed, sub_breed=sub_breed)
    base_check(result, expected_type='str' if count == 'random' else 'list', count=count)
    chk_breed(result, breed=breed, sub_breed=sub_breed)


@pytest.mark.parametrize('method', ['by_breed', 'by_breed_random', 'by_sub_breed', 'by_sub_breed_random'])
def test_wrong_breed(method):
    breed, sub_breed = 'wrong', ('hound', 'wrong')
    if method == 'by_breed':
        result = by_breed(breed, status=404)
    elif method == 'by_breed_random':
        result = by_breed_random(breed, status=404)
    elif method == 'by_sub_breed':
        result = by_sub_breed(*sub_breed, status=404)
    else:
        result = by_sub_breed_random(*sub_breed, status=404)

    assert isinstance(result, str), 'Неверный тип ответа от сервера. Ожидается строка'
    assert 'Breed not found' in result, f'Ответ от сервера не содержит сообщение об ошибке: {result}'
