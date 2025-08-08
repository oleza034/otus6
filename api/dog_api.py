from api.base_api import BaseAPI
from models.dogs import AllBreeds, ByBreed, SubBreeds, RandomImage, RandomBreed, WrongDog
from main import create_logger


BASE_URL = 'https://dog.ceo'
api = BaseAPI(BASE_URL)
logger = create_logger(__name__)


def send_request(path: str, model, expected_status=200):
    # request to API
    status, result = api.request(path, expected_status = expected_status)
    logger.debug(result)

    # response checks
    keys = ['message', 'status']
    msg = f'Неверный ответ от сервера. Ожидается JSON с ключами {", ".join(keys)}'
    assert isinstance(result, dict) and all(k in result for k in keys), msg

    model = WrongDog if expected_status != 200 else model
    return model.model_validate(result)


def all_breeds(expected_status=200) -> dict:
    path = f'/api/breeds/list/all'
    return send_request(path, AllBreeds, expected_status=expected_status).message


def by_breed(breed: str, expected_status=200) -> list:
    path = f'/api/breed/{breed}/images'
    return send_request(path, ByBreed, expected_status=expected_status).message


def sub_breed(breed: str, expected_status=200) -> list:
    path = f'/api/breed/{breed}/list'
    return send_request(path, SubBreeds, expected_status=expected_status).message


def random_breed(breed: str, expected_status=200):
    path = f'/api/breed/{breed}/images/random'
    return send_request(path, RandomBreed, expected_status=expected_status).message


def random_image(expected_status=200):
    path = f'/api/breeds/image/random'
    return send_request(path, RandomImage, expected_status=expected_status).message


def negative(path: str, expected_status=404, expected_dog=None):
    expected_dog = expected_dog if expected_dog else WrongDog
    result = send_request(path, expected_dog, expected_status=expected_status).message
    assert (code := result.code) == expected_status, f'В ответе JSON {code=}. Ожидается {expected_status}'
    return result