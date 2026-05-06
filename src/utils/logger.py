"""
Модуль логирования.
"""
import logging
from pathlib import Path


def get_logger(name: str, log_file: Path = None) -> logging.Logger:
    """
    Получение логгера.
    
    Args:
        name: Имя логгера
        log_file: Путь к файлу лога
        
    Returns:
        logging.Logger: Логгер
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        if log_file:
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        logger.setLevel(logging.INFO)
    
    return logger