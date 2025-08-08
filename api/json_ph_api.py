import pytest
from pydantic import ValidationError
import json
from models.json_ph import *
from api.base_api import BaseAPI
from main import create_logger


api = BaseAPI('https://jsonplaceholder.typicode.com')
requests = {
    'posts': Posts,
    'comments': Comments,
    'albums': Albums,
    'photos': Photos,
    'todos': Todos,
    'users': Users
}
sub_requests = {
    'users': ['albums', 'todos', 'posts'],
    'albums': ['photos'],
    'posts': ['comments']
}
logger = create_logger(__name__)


def get_model(path):
    key = path.split('/')[-1]
    if key.isdigit() and '/' in path:
        key = path.split('/')[-2]
    return requests.get(key)


def request(
        path: str,
        method: str = 'GET',
        params: dict | None = None,
        data: str | dict | None = None,
        status: int = 200,
        empty = False
):
    # prepare request and send it
    path = path if path[0] == '/' else f'/{path}'
    msg = None
    if empty and (method == 'POST'):
        msg = f'BUG-1: Создаются данные с пропущенными обязательными полями'
    if method == 'DELETE' and status == 404:
        msg = f'BUG-2: Неверный статус в запросах DELETE с несуществующим ID'
    expected_status = status
    status, result = api.request(path, method=method, params=params, expected_status=status, data=data, xfail_msg=msg)

    # basic response check
    model = get_model(path) if not empty and 200 <= expected_status < 300 else None
    if bool(result) != bool(model):
        if result:
            msg = 'Получен непустой ответ на негативный запрос'
        elif method == 'DELETE':
            msg = 'BUG-3: пустой ответ от сервера на запросы DELETE (ожидается тело удаленного элемента)'
            logger.error(msg)
            pytest.xfail(msg)
        else:
            msg = 'Получен пустой ответ от сервера'
        logger.error(msg)
        pytest.fail(msg)

    # additional checks
    if method == 'PUT':
        # don't check response for PUT methods
        pass
    elif model:
        # otherwise check the full model
        if isinstance(result, dict):
            try:
                model.model_validate(result)
            except ValidationError as e:
                msg = f'Ошибка в результате: {str(e).split("\n")[0]}'
                logger.error(msg)
                raise ValueError(msg)
        else:
            for i in range(len(result)):
                try:
                    model.model_validate(result[i])
                except ValidationError as e:
                    msg = f'Ошибка в {i}-м результате: {str(e).split("\n")[0]}'
                    logger.error(msg)
                    raise ValueError(msg)
        logger.info(f'Response validated with model {model.__name__}')
    elif result:
        msg = f'Получен непустой ответ в негативном сценарии'
        logger.error(msg)
        raise ValueError(msg)
    else:
        logger.info(f'Response not validated because of empty model')

    return result