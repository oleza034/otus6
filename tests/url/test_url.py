import requests
from http.client import responses
from main import create_logger
from requests.exceptions import RequestException

logger = create_logger(__name__)


def test_request(url, status):
    """Test for response status code for URL"""
    expected_status = status
    try:
        logger.info(f'requesting {url} with {expected_status=}')
        response = requests.get(url)
    except RequestException as e:
        msg = f'Error requesting {url}: {e.strerror}'
        logger.error(msg)
        raise ValueError(msg)

    status = response.status_code
    code = responses.get(status, f'{status}')
    content_type = response.headers.get('Content-Type')
    logger.info("Response: %d %s, Content-Type: %s", status, code, content_type)
    assert status == expected_status, f'Expected status code {expected_status} for {url=} but got {status}'
