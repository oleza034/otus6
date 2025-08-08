import os
import sys
from pathlib import Path
import logging
from datetime import datetime


PROJECT_ROOT = Path(__file__).parent
OUTPUT_PATH = os.path.join(PROJECT_ROOT, 'downloads')
LOG_PATH = os.path.join(PROJECT_ROOT, 'logs')
LOGGER_FILE_NAME = '%Y-%m-%d.log'
LOGGER_FORMAT = '%(asctime)s - %(levelname)s - %(name)s - %(message)s'
LOG_CONSOLE_LEVEL = logging.INFO
LOG_FILE_LEVEL = logging.DEBUG
log_created = False


if __name__ == '__main__':
    pass


def unique(items):
    if not (items and (isinstance(items, list) or isinstance(items, tuple))):
        return items
    result = []
    for item in items:
        if item not in result:
            result.append(item)
    return result if isinstance(items, list) else tuple(result)


def mkdir(path, wipe_old=True):
    """
    Creates a directory if it doesn't exist
    :param path: path to create directory
    :param wipe_old: whether to remove old files in folder or not
    """

    def created(file_path):
        """special function to get file creation or modification date and time"""
        date = None
        try:
            date = os.path.getctime(file_path)
        except AttributeError:
            try:
                stat = os.stat(file_path)
                if hasattr(stat, 'st_birthtime'):
                    date = stat.st_birthtime
                if not date and hasattr(stat, 'st_mtime'):
                    date = stat.st_mtime
            except AttributeError:
                pass
        if date:
            return datetime.fromtimestamp(date)
        return datetime.now()

    # Checks if path exists
    if os.path.exists(path):
        # wipe files created 24 or more hours in before
        if wipe_old:
            files = os.listdir(path)
            for file in files:
                file_path = os.path.join(path, file)
                dt_created = created(file_path)
                if (datetime.now() - dt_created).days:
                    try:
                        os.remove(file_path)
                    except OSError:
                        pass
    else:
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)


def create_logger(name=__name__, fmt=LOGGER_FORMAT):
    global log_created
    logger = logging.getLogger(name)

    # Форматирование логов
    formatter = logging.Formatter(fmt)

    # Создаем обработчик для вывода логов в консоль
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(LOG_CONSOLE_LEVEL)

    # Создаем обработчик для записи логов в файл
    mkdir(LOG_PATH)
    full_path = os.path.join(LOG_PATH, datetime.now().strftime(LOGGER_FILE_NAME))
    file_handler = logging.FileHandler(full_path, encoding='utf-8')
    file_handler.setLevel(LOG_FILE_LEVEL)
    file_handler.setFormatter(formatter)

    # Добавляем обработчики к логгеру
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    logger.setLevel(min(LOG_FILE_LEVEL, LOG_CONSOLE_LEVEL))

    if not log_created:
        logger.info(f'{"=" * 20} log started {"=" * 20}')
    log_created = True
    return logger


# check that downloads folder exists and remove old files in it
mkdir(OUTPUT_PATH)
