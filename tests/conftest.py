import pytest
from time import sleep


@pytest.fixture(scope='function', autouse=True)
def wait_between_requests():
    yield

    sleep(.2)
