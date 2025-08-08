import json
import os.path
from random import choice, random, randint
from api.base_api import BaseAPI
from main import OUTPUT_PATH, mkdir, create_logger
from uuid import UUID, uuid4
from models.breweries import SingleBrewery, WrongBrewery, MetaBrewery
from faker import Faker

logger = create_logger(__name__)


BASE_URL = 'https://api.openbrewerydb.org'
BASE_PATH = '/v1/breweries'
CACHE_FILE = 'brewery-catalog.json'
api = BaseAPI(BASE_URL, BASE_PATH)
filter_params = {
    'brewery_type': 'by_type',
    'city': 'by_city',
    'country': 'by_country',
    'id': 'by_ids',
    'name': 'by_name',
    'postal_code': 'by_postal',
    'state': 'by_state',
}
sorting_params = [
    'address_1',
    'address_2',
    'address_3',
    'brewery_type',
    'city',
    'country',
    'id',
    'name',
    'phone',
    'postal_code',
    'state',
    'state_province',
    'street',
    'website_url'
]
text_fields = [
    'name', 'brewery_type', 'address_1', 'address_2', 'address_3', 'city', 'state_province', 'postal_code',
    'country', 'phone', 'website_url', 'state', 'street']


def save_response(response) -> bool:
    """Writes brewery catalog (response) to a file"""
    full_name = os.path.join(OUTPUT_PATH, CACHE_FILE)
    mkdir(OUTPUT_PATH)

    try:
        with open (full_name, 'w') as f:
            f.write(json.dumps(response))
    except OSError:
        return False
    return True


def get_breweries():
    """Gets all breweries from API and saves them to file"""
    response = get('', params={'per_page': 200, 'page': 1})
    save_response(response)
    return response


def old_response() -> list:
    """Reads old breweries response from file. In case file not exists, gets brewery catalog"""
    full_name = os.path.join(OUTPUT_PATH, CACHE_FILE)
    if not os.path.exists(full_name):
        response = get_breweries()
        save_response(response)
        return response
    try:
        with open(full_name, 'r') as f:
            response = json.loads(f.read())
    except OSError as e:
        raise ValueError('Error reading brewery catalog: {}'.format(e.strerror))
    return response


def is_uuid(value, version=4):
    """Checks if value is UUID"""
    if not isinstance(value, str):
        return False
    value = value[1:] if value and value[0] == '/' else value
    try:
        uuid_obj = UUID(value, version=version)
    except ValueError:
        return False
    return str(uuid_obj) == value


def random_uuid():
    """Random UUID generator"""
    return str(uuid4())


def rand_bool():
    """Random boolean value"""
    return random() < .5


def validate_model(data: dict | list, validator='dict'):
    """
    Validates input data with pydantic model
    :param data: data to be validated
    :param validator: validates data as 'dict', 'list' or 'error' model
    """
    if validator == 'list':
        assert isinstance(data, list), f'Response should be a list. Got {type(data).__name__}'
        for i in range(len(data)):
            item = data[i]
            try:
                SingleBrewery.model_validate(item)
            except ValueError as e:
                logger.debug(f'Error in result:', json.dumps(item, ensure_ascii=False, indent=2), sep='\n')
                raise ValueError(f'Error in {i}th brewery: {e}')
    elif validator == 'dict':
        SingleBrewery.model_validate(data)
    elif validator == 'meta':
        MetaBrewery.model_validate(data)
    else:
        WrongBrewery.model_validate(data)

    return data


def get(sub_path='', params=None, expected_status=200, validate=True) -> (dict | list):
    """
    Sends a GET request to the API and returns the response.
    :param sub_path: Sub path relative to the API endpoint
    :param params: Query parameters
    :param expected_status: Expected status code
    :param validate: Validate response with Pydantic model
    """
    # make sure sub_path starts with '/'
    sub_path = sub_path if not sub_path or sub_path[0] == '/' else f'/{sub_path}'

    # get response
    errors = ['message', 'error']
    if sub_path.startswith('/random'):
        errors.append('code')
    status, response = api.request(sub_path, params=params, expected_status=expected_status, error_fields=errors)

    # types of response results, by request
    types = {
        '': 'list',
        '/uuid': 'dict',
        '/random': 'list',
        '/search': 'list',
        '/autocomplete': 'list',
        '/meta': 'meta'
    }

    # check response model by pydantic validators
    if expected_status == 200:
        # determine which response type should be: dict or list
        check_path = '/uuid' if is_uuid(sub_path) else sub_path
        assert check_path in types, f'expected_status may not be other than 200 for known sub_paths {sub_path}'
        _type = types.get(check_path)
    else:
        _type = 'error'

    return validate_model(response, _type) if validate else response


def random_string(max_words=3, no_words=False):
    """1 or more random words"""
    def no_word():
        length = randint(8, 18)
        letters_lower = 'abcdefghijklmnopqrstuvwxyz'
        symbols = letters_lower + letters_lower.upper() + '0123456789'
        return ''.join(choice(symbols) for _ in range(length))

    number = randint(1, max_words)
    if no_words:
        return ' '.join(no_word() for _ in range(number))
    faker = Faker()
    return ' '.join([faker.word() for _ in range(number)])


def rand_float(a: float, b: float) -> float:
    """Random float"""
    return a + (b - a) * random()


def invalid_value():
    """some value that is not a string"""
    value_type = choice(['int', 'float', 'bool', 'none'])
    if value_type == 'int':
        return randint(1, 100)
    elif value_type == 'float':
        return random() * 100 - 50
    elif value_type == 'bool':
        return rand_bool()
    else:
        return None


def get_params(params: dict | None):
    def sep(key):
        return ',' if key == 'id' else choice('_ ')

    return {
        filter_params.get(k, k):
            sep(k).join(v) if isinstance(v, list) else v
        for k, v in params.items()} if params else None
