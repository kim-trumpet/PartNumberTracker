"""
Менеджер базы данных.
"""
import logging
from pathlib import Path

from sqlalchemy import create_engine, event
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
            
            # Создаем движок SQLite с оптимизацией
            self.engine = create_engine(
                f"sqlite:///{self.db_path}",
                echo=False,  # Включить для отладки SQL запросов
                connect_args={"check_same_thread": False},
                pool_pre_ping=True,  # Проверка соединения перед использованием
                pool_recycle=3600,  # Переподключение через час
            )
            
            # Оптимизация SQLite для производительности
            @event.listens_for(self.engine, "connect")
            def set_sqlite_pragma(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")  # Режим WAL для лучшей производительности
                cursor.execute("PRAGMA synchronous=NORMAL")  # Баланс между безопасностью и скоростью
                cursor.execute("PRAGMA cache_size=10000")  # Увеличение кэша
                cursor.execute("PRAGMA temp_store=MEMORY")  # Временные таблицы в памяти
                cursor.close()
            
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
