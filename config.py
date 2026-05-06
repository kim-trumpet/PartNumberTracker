"""
Конфигурация приложения.
"""
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from typing import Dict, List


@dataclass
class StageConfig:
    """Конфигурация этапа бизнес-процесса."""
    name: str
    order: int
    time_limit_days: int
    description: str = ""


@dataclass
class AppConfig:
    """Основная конфигурация приложения."""
    
    # Пути
    base_dir: Path = Path(__file__).parent.parent
    data_dir: Path = field(default_factory=lambda: Path(__file__).parent.parent / "data")
    imports_dir: Path = field(default_factory=lambda: Path(__file__).parent.parent / "imports")
    exports_dir: Path = field(default_factory=lambda: Path(__file__).parent.parent / "exports")
    
    # База данных
    db_path: Path = field(default_factory=lambda: Path(__file__).parent.parent / "data" / "partnumbers.db")
    
    # Этапы бизнес-процесса (настраиваемые)
    stages: Dict[str, StageConfig] = field(default_factory=lambda: {
        "new": StageConfig("Новая заявка", 1, 1, "Заявка получена"),
        "quoting": StageConfig("Запрос квот", 2, 3, "Запрос цен у поставщиков"),
        "quotation_received": StageConfig("Квоты получены", 3, 2, "Получены цены"),
        "cp_preparation": StageConfig("Подготовка КП", 4, 5, "Формирование коммерческого предложения"),
        "cp_sent": StageConfig("КП отправлено", 5, 7, "Ожидание ответа заказчика"),
        "order_confirmed": StageConfig("Заказ подтвержден", 6, 2, "Заказчик согласен"),
        "invoice_created": StageConfig("Счет выставлен", 7, 3, "Счет создан"),
        "order_placed": StageConfig("Размещен заказ", 8, 14, "Ожидание поставки"),
        "shipped": StageConfig("Отгружено", 9, 5, "Товар отгружен"),
        "completed": StageConfig("Закрыто", 10, 0, "Заявка закрыта"),
        "cancelled": StageConfig("Отменено", 11, 0, "Заявка отменена"),
    })
    
    # Настройки уведомлений
    notification_enabled: bool = True
    notification_check_interval_minutes: int = 60
    
    # Настройки UI
    window_width: int = 1400
    window_height: int = 900
    
    def __post_init__(self):
        """Создание директорий при инициализации."""
        self.data_dir.mkdir(exist_ok=True)
        self.imports_dir.mkdir(exist_ok=True)
        self.exports_dir.mkdir(exist_ok=True)


# Глобальный экземпляр конфигурации
config = AppConfig()