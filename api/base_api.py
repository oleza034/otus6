import json
import os
from json import JSONDecodeError
from urllib.parse import urlencode

import requests
import pytest
from http.client import responses
from main import create_logger, mkdir


def get_path(*path_parts):
    return ''.join(p for p in path_parts if p)


logger = create_logger(__name__)


class BaseAPI:
    base_url, base_path = None, None
    _session: requests.Session

    def __init__(self, base_url=None, base_path=None):
        self.base_url = base_url if base_url else self.base_url
        self.base_path = base_path if base_path else self.base_path
        self._session = requests.Session()

    def request(
            self,
            path: str | None = None,
            method: str ='GET',
            url: str | None = None,
            expected_status: int | None = None,
            output_file_name: str | None = None,
            headers: dict | None = None,
            xfail_msg: str | None = None,
            error_fields: str | list | None = None,
            data: dict | None = None,
            params: dict | None = None,
            **kwargs
    ):
        """
        Sends a request to the API, validates status code and returns response
        :param path: path relative to the base_url and base_path
        :param method: request method
        :param url: request url. Optional, replaces related path with the complete url
        :param expected_status: expected status code
        :param output_file_name: specifies output file name in case the response is being saved to file
        :param headers: request headers
        :param xfail_msg: if provided, checking wrong status code will XFAIL test instead of FAIL
        :param error_fields: names of fields in response with error message
        :param data: request body
        :param kwargs: additional arguments passed to request
        :param params: URL parameters to pass to request
        :return: response JSON object
        """
        if url is None:
            url = get_path(self.base_url, self.base_path, path)
        headers = headers if headers else {}
        if not output_file_name:
            headers['Accept'] = headers.get('Accept', 'application/json')
        stream = bool(output_file_name)
        if params:
            # converting boolean values into JSON representation: True -> true, False -> false
            params = {k: str(v).lower() if type(v) is bool else v for k, v in params.items()}
            logger.info(f'Requesting {method} {url}?{urlencode(params)} with {expected_status=}, {kwargs=}')
        elif data:
            logger.info(f'Requesting {method} {url} with {expected_status=}, {data=}')
        else:
            logger.info(f'Requesting {method} {url} with {expected_status=}, {kwargs=}')
        if data:
            headers['Content-Type'] = 'application/json'
            data = data if isinstance(data, str) else json.dumps(data)
        try:
            response = self._session.request(
                method,
                url,
                params=params,
                stream=stream,
                headers=headers,
                data=data,
                **kwargs
            )
        except requests.exceptions.RequestException as e:
            text = str(e).split("\n")[0]
            logger.error(f'Request {method} {url} failed with RequestException {text}')
            raise ValueError(f'Request {method} {url} failed with exception: {text}')
        status = response.status_code
        code = responses.get(status, f'{status}')

        content_type = response.headers.get('Content-Type', '').split(';')[0]
        if output_file_name:
            # save response to a file with chunks
            mkdir(os.path.dirname(output_file_name))
            with open(output_file_name, 'wb') as f:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        f.write(chunk)
            logger.info("Response: %d %s, Content-Type: %s", status, code, content_type)
            return status, output_file_name

        result: list | dict | str | None = None
        error_fields = error_fields if isinstance(error_fields, (list, tuple)) \
            else [error_fields] if error_fields else ['message', 'error']
        if content_type == 'application/json':
            try:
                result: list | dict = response.json()
            except JSONDecodeError:
                logger.error(f"Error decoding JSON response: %s", response)
                pass
            # log different messages, depending on response
            debug_data = result
            if isinstance(result, list):
                count = len(result)
                logger.info("Response: %d %s, Content-Type: %s, %s items", status, code, content_type, count)
                debug_data = [result[0]] if result else result
            elif keys := [k for k in error_fields if k in result] if status >= 400 else None:
                logger.info("Response: %d %s, Content-Type: %s: %s", status, code, content_type, result[keys[0]])
            else:
                logger.info("Response: %d %s, Content-Type: %s", status, code, content_type)
            logger.debug(f'Response: {json.dumps(debug_data, indent=2, ensure_ascii=False)}')
            if not status or status == expected_status:
                return status, result
        else:
            result = response.text
            logger.info(f'Response: %d %s, Content-Type: %s', status, code, content_type)
            logger.debug(f'Response: {result}')

        if expected_status and expected_status != status:
            msg = ''
            if response.headers.get('Content-Type') == 'application/json':
                errors = {k: result[k] for k in error_fields if k in result} if isinstance(result, dict) else {}
                msg = f'. {"; ".join(f"{k}: {v}" for k, v in errors.items())}' if errors else ''
            if xfail_msg:
                logger.error(xfail_msg)
                pytest.xfail(xfail_msg)
            logger.error(f'Error. Wrong status {status}. Expected {expected_status}{msg}')
            pytest.fail(f'Неверный статус ответа от сервера: {status}, ожидается {expected_status}')

        if isinstance(result, str) and content_type != 'application/json':
            try:
                result = response.json()
                length = len(result) if isinstance(result, list) else 1
                if content_type:
                    logger.warning('Wrong content-type: %s, Code: %d, %d items', content_type, status, length)
                else:
                    logger.warning('Missing content-type. Code: %d, %d items', code, length)
            except JSONDecodeError:
                pass
        return status, result
