import pytest


def pytest_addoption(parser) -> None:
    parser.addoption('--url', type=str, default='https://ya.ru', help='URL for testing')
    parser.addoption('--status', '--status-code', type=int, default=200, help='HTTP status code')


@pytest.fixture(scope='session')
def url(request) -> str:
    return request.config.getoption('url')


@pytest.fixture(scope='session')
def status(request) -> int:
    return request.config.getoption('status')
