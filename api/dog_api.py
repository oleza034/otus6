from api.api import get


BASE_URL = 'https://dog.ceo/api'


def list_breeds():
    return get(f'{BASE_URL}/breeds/list/all')


def random_image(count=None):
    url = f'{BASE_URL}/breeds/image/random'
    if count:
        url += f'/{count}'
    return get(url, return_key='message')


def by_breed(breed, status=200):
    return get(f'{BASE_URL}/breed/{breed}/images', status=status, return_key='message')


def by_breed_random(breed, count=None, status=200):
    url = f'{BASE_URL}/breed/{breed}/images/random'
    if count:
        url += f'/{count}'
    return get(url, status=status, return_key='message')


def by_sub_breed(breed, sub_breed, status=200):
    return get(f'{BASE_URL}/breed/{breed}/{sub_breed}/images', status=status, return_key='message')


def by_sub_breed_random(breed, sub_breed, count=None, status=200):
    url = f'{BASE_URL}/breed/{breed}/{sub_breed}/images/random'
    if count:
        url += f'/{count}'
    return get(url, status=status, return_key='message')
