"""Точка входа."""
import sys
import logging
from pathlib import Path

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from config import config
from ui.main_window import MainWindow


def setup_logging():
    """Настройка логов."""
    log_file = config.data_dir / "app.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)


def main():
    """Запуск."""
    setup_logging()
    
    app = QApplication(sys.argv)
    app.setApplicationName("PartNumber Tracker")
    
    font = QFont("Segoe UI", 9)
    app.setFont(font)
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()