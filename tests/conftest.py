import logging
import pytest
from datetime import datetime
from os.path import join as path_join, dirname
from pathlib import Path


LOG_WIDTH = 100
logger = logging.getLogger()


def init_log():
    path = Path(path_join(dirname(__file__), 'log'))
    path.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_file = path_join(path, f'test_{ts}.log')
    logging.basicConfig(filename=log_file, format='%(asctime)s - %(levelname)s - %(message)s')
    return log_file


@pytest.fixture(autouse=True)
def log_test(request):
    """Logging test start and end results"""
    def header(msg, fill: str = '='):
        """print header like === THIS ==="""
        w = LOG_WIDTH - len(msg) - 2
        w1 = w // 2
        w2 = w - w1
        return '\n' + fill * w1 + f' {msg} ' + fill * w2

    name = request.node.name
    if request.function:
        if doc := request.function.__doc__:
            if '[' in name:
                name = f'{doc} (' + name[name.index('[')+1:-1] + ')'
            else:
                name = doc

    logger.info(header(f'TEST {name} STARTED'))

    yield

    report = request.node.report_call if hasattr(request.node, 'report_call') else None
    status = 'ended'
    if report:
        status = 'succeeded' if report.passed else \
            'failed' if report.failed else \
            'skipped' if report.skipped else status

    logger.info(header(f'{name} {status}', fill='-'))
