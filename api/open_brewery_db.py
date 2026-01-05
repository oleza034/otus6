from api.api import get


BASE_URL = 'https://api.openbrewerydb.org/v1/breweries/'


def get_single(uuid: str, expected_status=200):
    """Gets a single brewery by its UUID"""
    url = f'{BASE_URL}{uuid}'
    return get(url, status=expected_status)


def list_breweries(params=None, expected_status=200):
    url = BASE_URL
    return get(url, params=params, status=expected_status)


def random_brewery(params=None, expected_status=200):
    url = f'{BASE_URL}random'
    return get(url, params=params, status=expected_status)


def search_breweries(params=None, expected_status=200):
    url = f'{BASE_URL}search'
    return get(url, params=params, status=expected_status)


def metadata(params=None, expected_status=200):
    url = f'{BASE_URL}meta'
    return get(url, params=params, status=expected_status)
