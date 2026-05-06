"""
Модуль работы с базой данных SQLite.
"""
import logging
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from models import Base
from config import config

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Менеджер базы данных."""
    
    def __init__(self, db_path: Path = None):
        """
        Инициализация подключения к БД.
        
        Args:
            db_path: Путь к файлу базы данных
        """
        self.db_path = db_path or config.db_path
        self.engine = None
        self.SessionLocal = None
        
    def connect(self):
        """Создание подключения к базе данных."""
        try:
            # Создаем директорию если не существует
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Создаем движок SQLite
            self.engine = create_engine(
                f"sqlite:///{self.db_path}",
                echo=False,  # Включить для отладки SQL запросов
                connect_args={"check_same_thread": False}
            )
            
            # Создаем сессию
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            # Создаем все таблицы
            Base.metadata.create_all(bind=self.engine)
            
            logger.info(f"База данных подключена: {self.db_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка подключения к БД: {e}")
            return False
    
    def get_session(self) -> Session:
        """
        Получение сессии для работы с БД.
        
        Returns:
            Session: Сессия SQLAlchemy
        """
        if not self.SessionLocal:
            self.connect()
        return self.SessionLocal()
    
    def close(self):
        """Закрытие подключения."""
        if self.engine:
            self.engine.dispose()
            logger.info("База данных отключена")


# Глобальный экземпляр
db_manager = DatabaseManager()


def get_db() -> Session:
    """
    Генератор для получения сессии БД (для использования в dependency injection).
    
    Yields:
        Session: Сессия базы данных
    """
    session = db_manager.get_session()
    try:
        yield session
    finally:
        session.close()
