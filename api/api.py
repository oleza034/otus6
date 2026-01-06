import json
import pytest
from logging import getLogger
from requests import request
from urllib.parse import urlencode


logger = getLogger(__name__)


def chk_status(status, expected):
    """If expected status provided, checks status"""
    if expected and status != expected:
        msg = f'Server returned status {status}, expected {expected}'
        logger.error(msg)
        pytest.fail(msg)


def get_response(response, return_key=None, msg='', force_json=False):
    """Checks and logs response"""
    if force_json or response.headers.get('Content-Type') == 'application/json':
        result = response.json()
        if return_key:
            if return_key not in result:
                pytest.fail(f'Key {return_key!r} not in result')
            value = result.get(return_key)
            print_value = f'{value=}'
            if len(print_value) > 200:
                print_value = print_value[:200] + '...'
            logger.info(f'{msg}; {return_key} {print_value}')
            return value
        else:
            logger.info(f'{msg}')
        logger.debug(json.dumps(result, indent=2, ensure_ascii=False))
        return result
    else:
        logger.info(f'{msg} (not JSON!!!)')
        logger.debug(response.text)
    return None


def get(url, params=None, return_key=None, force_json=False, status=None):
    """
    Common GET request
    :param url: URL to request
    :param params: Dictionary of parameters
    :param return_key: specific JSON key to return
    :param force_json: if True, forces to read response as JSON
    :param status: if provided, check status code
    :return: response OR specific response key
    """
    params_str = urlencode(params) if params else ''
    url = url + ('&' if '?' in url else '?') + params_str
    response = request('GET', url)
    resp_status = response.status_code
    chk_status(resp_status, status)
    return get_response(response, return_key, f'GET {url}, {params=} ==> status={resp_status}',
                        force_json=force_json)


def post(url, data=None, headers=None, return_key=None, status=None, method='POST'):
    """
    Common POST request
    :param url: URL to request
    :param data: Dictionary of parameters
    :param headers: Dictionary of HTTP headers
    :param return_key: specific JSON key to return
    :param status: if provided, check status code
    :param method: method (POST by default)
    :return: response OR specific response key
    """
    if data:
        headers = headers if isinstance(headers, dict) else {}
        headers['Content-Type'] = headers.get('Content-Type', 'application/json; charset=utf-8')
    response = request(method, url, data=data, headers=headers)
    resp_status = response.status_code
    chk_status(resp_status, status)
    return get_response(response, return_key, f'{method} {url} ==> status={resp_status}')


def put(url, data=None, headers=None, return_key=None, status=None):
    """
    Common POST request
    :param url: URL to request
    :param data: Dictionary of parameters
    :param headers: Dictionary of HTTP headers
    :param return_key: specific JSON key to return
    :param status: if provided, check status code
    :return: response OR specific response key
    """
    return post(url, data=data, headers=headers, return_key=return_key, status=status, method='PUT')


def patch(url, data=None, headers=None, return_key=None, status=None):
    """
    Common POST request
    :param url: URL to request
    :param data: Dictionary of parameters
    :param headers: Dictionary of HTTP headers
    :param return_key: specific JSON key to return
    :param status: if provided, check status code
    :return: response OR specific response key
    """
    return post(url, data=data, headers=headers, return_key=return_key, status=status, method='PATCH')


def delete(url, return_key=None, status=None):
    """
    Common POST request
    :param url: URL to request
    :param data: Dictionary of parameters
    :param headers: Dictionary of HTTP headers
    :param return_key: specific JSON key to return
    :param status: if provided, check status code
    :return: response OR specific response key
    """
    response = request('DELETE', url)
    resp_status = response.status_code
    chk_status(resp_status, status)
    return get_response(response, return_key, f'DELETE {url} ==> status={resp_status}')
