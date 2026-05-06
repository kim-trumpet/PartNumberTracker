"""
Главное окно приложения.
"""
import logging
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QGroupBox, QTabWidget,
    QMenuBar, QMenu, QAction, QToolBar, QStatusBar,
    QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt

from config import config
from database import db_manager
from services.excel_importer import ExcelImporter
from services.tracking_service import TrackingService
from ui.tables import PartNumbersTableView

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Главное окно приложения."""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("PartNumber Tracker - Система трекинга электронных компонентов")
        self.setGeometry(100, 100, config.window_width, config.window_height)
        
        # Инициализация сервисов
        self.db_manager = db_manager
        self.excel_importer = ExcelImporter(self.db_manager)
        
        # Подключение к БД
        if not self.db_manager.connect():
            QMessageBox.critical(self, "Ошибка", "Не удалось подключиться к базе данных")
            return
        
        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._setup_statusbar()
        
        logger.info("Главное окно инициализировано")
    
    def _setup_ui(self):
        """Настройка пользовательского интерфейса."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        
        # Вкладки
        self.tabs = QTabWidget()
        
        # Вкладка 1: Список партномеров
        self.tab_list = QWidget()
        self._setup_tab_list()
        self.tabs.addTab(self.tab_list, "📋 Список партномеров")
        
        # Вкладка 2: Канбан-доска
        self.tab_kanban = QWidget()
        self._setup_tab_kanban()
        self.tabs.addTab(self.tab_kanban, "📊 Канбан-доска")
        
        # Вкладка 3: Статистика
        self.tab_stats = QWidget()
        self._setup_tab_stats()
        self.tabs.addTab(self.tab_stats, "📈 Статистика")
        
        main_layout.addWidget(self.tabs)
    
    def _setup_tab_list(self):
        """Настройка вкладки со списком."""
        layout = QVBoxLayout(self.tab_list)
        
        # Панель инструментов
        toolbar = QHBoxLayout()
        
        btn_import = QPushButton("📥 Импорт из Excel")
        btn_import.clicked.connect(self._import_excel)
        toolbar.addWidget(btn_import)
        
        btn_refresh = QPushButton("🔄 Обновить")
        btn_refresh.clicked.connect(self._refresh_data)
        toolbar.addWidget(btn_refresh)
        
        toolbar.addStretch()
        
        # Фильтры
        filter_group = QGroupBox("Фильтры")
        filter_layout = QHBoxLayout(filter_group)
        
        self.filter_stage = QPushButton("Все этапы ▼")
        self.filter_stage.clicked.connect(self._show_stage_filter_menu)
        filter_layout.addWidget(self.filter_stage)
        
        self.filter_text = QLabel("Поиск: ")
        filter_layout.addWidget(self.filter_text)
        
        layout.addLayout(toolbar)
        layout.addWidget(filter_group)
        
        # Таблица
        self.table_view = PartNumbersTableView(self.db_manager)
        layout.addWidget(self.table_view)
    
    def _setup_tab_kanban(self):
        """Настройка вкладки с канбан-доской."""
        layout = QVBoxLayout(self.tab_kanban)
        
        label = QLabel("Канбан-доска (в разработке)")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        
        # Здесь будет канбан-доска
        # TODO: Реализовать канбан
    
    def _setup_tab_stats(self):
        """Настройка вкладки статистики."""
        layout = QVBoxLayout(self.tab_stats)
        
        label = QLabel("Статистика и отчеты (в разработке)")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        
        # Здесь будет статистика
        # TODO: Реализовать статистику
    
    def _setup_menu(self):
        """Настройка меню."""
        menubar = self.menuBar()
        
        # Меню Файл
        file_menu = menubar.addMenu("📁 Файл")
        
        import_action = QAction("📥 Импорт из Excel", self)
        import_action.setShortcut("Ctrl+I")
        import_action.triggered.connect(self._import_excel)
        file_menu.addAction(import_action)
        
        export_action = QAction("📤 Экспорт в Excel", self)
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self._export_excel)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("🚪 Выход", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Меню Вид
        view_menu = menubar.addMenu("👁 Вид")
        
        refresh_action = QAction("🔄 Обновить", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self._refresh_data)
        view_menu.addAction(refresh_action)
        
        # Меню Сервис
        service_menu = menubar.addMenu("⚙ Сервис")
        
        check_overdue_action = QAction("⏰ Проверить просрочки", self)
        check_overdue_action.triggered.connect(self._check_overdue)
        service_menu.addAction(check_overdue_action)
        
        # Меню Справка
        help_menu = menubar.addMenu("❓ Справка")
        
        about_action = QAction("О программе", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _setup_toolbar(self):
        """Настройка панели инструментов."""
        toolbar = QToolBar("Основные действия")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # Добавление действий
        toolbar.addAction("📥 Импорт", self._import_excel)
        toolbar.addSeparator()
        toolbar.addAction("🔄 Обновить", self._refresh_data)
        toolbar.addSeparator()
        toolbar.addAction("⏰ Просрочки", self._check_overdue)
    
    def _setup_statusbar(self):
        """Настройка строки состояния."""
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("Готов к работе")
    
    def _import_excel(self):
        """Импорт данных из Excel."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите Excel файл",
            str(config.imports_dir),
            "Excel файлы (*.xlsx *.xls)"
        )
        
        if file_path:
            self.statusbar.showMessage(f"Импорт файла: {file_path}")
            
            result = self.excel_importer.import_from_excel(
                file_path=Path(file_path),
                application_number=None
            )
            
            if result["success"]:
                QMessageBox.information(
                    self,
                    "Импорт завершен",
                    f"Успешно импортировано {result['part_numbers_imported']} партномеров\n"
                    f"ID заявки: {result['application_id']}"
                )
                self._refresh_data()
            else:
                error_text = "\n".join(result["errors"])
                QMessageBox.warning(
                    self,
                    "Ошибка импорта",
                    f"Произошли ошибки:\n{error_text}"
                )
            
            self.statusbar.showMessage("Готов к работе")
    
    def _export_excel(self):
        """Экспорт данных в Excel."""
        QMessageBox.information(self, "Экспорт", "Функция экспорта в разработке")
    
    def _refresh_data(self):
        """Обновление данных."""
        self.table_view.refresh()
        self.statusbar.showMessage("Данные обновлены")
    
    def _check_overdue(self):
        """Проверка просроченных этапов."""
        session = self.db_manager.get_session()
        try:
            tracking_service = TrackingService(session)
            notifications = tracking_service.check_overdue()
            
            if notifications:
                msg = f"Найдено просрочек: {len(notifications)}\n\n"
                for notif in notifications[:10]:  # Показываем первые 10
                    msg += f"{notif.message}\n"
                
                if len(notifications) > 10:
                    msg += f"\n... и еще {len(notifications) - 10}"
                
                QMessageBox.warning(self, "Просроченные этапы", msg)
            else:
                QMessageBox.information(self, "Просрочки", "Просрочек не найдено")
        
        finally:
            session.close()
    
    def _show_stage_filter_menu(self):
        """Показ меню фильтра по этапам."""
        # TODO: Реализовать фильтр
        QMessageBox.information(self, "Фильтр", "Фильтр по этапам в разработке")
    
    def _show_about(self):
        """Показ информации о программе."""
        QMessageBox.about(
            self,
            "О программе",
            "PartNumber Tracker v0.1\n\n"
            "Система трекинга электронных компонентов\n\n"
            "© 2024"
        )
    
    def closeEvent(self, event):
        """Обработка закрытия окна."""
        reply = QMessageBox.question(
            self,
            "Выход",
            "Вы действительно хотите выйти?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.db_manager.close()
            event.accept()
        else:
            event.ignore()
