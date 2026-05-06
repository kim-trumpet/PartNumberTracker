"""
Таблицы для отображения данных.
"""
import logging
from datetime import datetime
from typing import List, Optional, Any

from PyQt6.QtWidgets import (
    QAbstractTableModel, QTableView, QAbstractItemView, 
    QHeaderView, QModelIndex, QMenu, QAction, QDialog,
    QVBoxLayout, QGroupBox, QLabel, QTextEdit, QDialogButtonBox,
    QMessageBox
)
from PyQt6.QtCore import Qt, QAbstractTableModel
from PyQt6.QtGui import QColor

from models import PartNumber, PartNumberHistory
from database import DatabaseManager
from services.tracking_service import TrackingService
from config import config

logger = logging.getLogger(__name__)


class PartNumbersTableModel(QAbstractTableModel):
    """Модель таблицы партномеров."""
    
    HEADERS = [
        "№", "Партномер", "Наименование", "Производитель",
        "Количество", "Этап", "Дней на этапе", "Цена (квота)",
        "Поставщик", "Дата поставки"
    ]
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db_manager = db_manager
        self.data_list: List[PartNumber] = []
        self.load_data()
    
    def load_data(self):
        """Загрузка данных из БД."""
        session = self.db_manager.get_session()
        try:
            # Используем yield_per для эффективной работы с большими наборами данных
            self.data_list = session.query(PartNumber).filter(
                PartNumber.is_active == True,
                PartNumber.deleted == False
            ).order_by(PartNumber.created_at.desc()).yield_per(100).all()
        finally:
            session.close()
    
    def rowCount(self, parent: QModelIndex = None) -> int:
        return len(self.data_list)
    
    def columnCount(self, parent: QModelIndex = None) -> int:
        return len(self.HEADERS)
    
    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        
        row = index.row()
        col = index.column()
        part_number = self.data_list[row]
        
        if role == Qt.ItemDataRole.DisplayRole:
            return self._get_display_value(part_number, col)
        
        elif role == Qt.ItemDataRole.BackgroundRole:
            return self._get_background_color(part_number, col)
        
        elif role == Qt.ItemDataRole.ForegroundRole:
            return self._get_foreground_color(part_number, col)
        
        return None
    
    def _get_display_value(self, pn: PartNumber, col: int) -> str:
        """Получение отображаемого значения."""
        if col == 0:  # №
            return str(pn.row_number or pn.id)
        elif col == 1:  # Партномер
            return pn.part_number
        elif col == 2:  # Наименование
            return pn.component_name or ""
        elif col == 3:  # Производитель
            return pn.manufacturer or ""
        elif col == 4:  # Количество
            return str(pn.quantity)
        elif col == 5:  # Этап
            stage_config = config.stages.get(pn.current_stage)
            return stage_config.name if stage_config else pn.current_stage
        elif col == 6:  # Дней на этапе
            days = (datetime.now() - pn.stage_changed_at).days if pn.stage_changed_at else 0
            return str(days)
        elif col == 7:  # Цена
            return f"{pn.quote_price:.2f}" if pn.quote_price else ""
        elif col == 8:  # Поставщик
            return pn.supplier or ""
        elif col == 9:  # Дата поставки
            return pn.delivery_date_actual.strftime("%d.%m.%Y") if pn.delivery_date_actual else ""
        
        return ""
    
    def _get_background_color(self, pn: PartNumber, col: int) -> Optional[QColor]:
        """Получение цвета фона."""
        # Подсветка просроченных этапов
        if col == 5:  # Колонка этапа
            stage_config = config.stages.get(pn.current_stage)
            if stage_config and stage_config.time_limit_days > 0:
                days_on_stage = (datetime.now() - pn.stage_changed_at).days
                if days_on_stage > stage_config.time_limit_days:
                    return QColor(255, 200, 200)  # Красный для просроченных
                elif days_on_stage > stage_config.time_limit_days * 0.8:
                    return QColor(255, 255, 200)  # Желтый для близких к просрочке
        
        return None
    
    def _get_foreground_color(self, pn: PartNumber, col: int) -> Optional[QColor]:
        """Получение цвета текста."""
        return None
    
    def headerData(self, section: int, orientation: Qt.Orientation, 
                   role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                return self.HEADERS[section]
            else:
                return str(section + 1)
        return None
    
    def get_part_number(self, row: int) -> Optional[PartNumber]:
        """Получение объекта PartNumber по строке."""
        if 0 <= row < len(self.data_list):
            return self.data_list[row]
        return None
    
    def refresh(self):
        """Обновление данных."""
        self.beginResetModel()
        self.load_data()
        self.endResetModel()


class PartNumbersTableView(QTableView):
    """Таблица для отображения партномеров."""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db_manager = db_manager
        
        # Установка модели
        self.model = PartNumbersTableModel(db_manager)
        self.setModel(self.model)
        
        # Настройка внешнего вида
        self._setup_view()
        
        # Контекстное меню
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
    
    def _setup_view(self):
        """Настройка представления."""
        # Выделение строк
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        
        # Чередование цветов строк
        self.setAlternatingRowColors(True)
        
        # Сортировка
        self.setSortingEnabled(True)
        
        # Размер шрифта
        # self.setFont(QFont("Arial", 9))
        
        # Автоподстройка ширины
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.verticalHeader().setVisible(False)
        
        # Растягивание последней колонки
        self.horizontalHeader().setStretchLastSection(True)
        
        # Двойной клик
        self.doubleClicked.connect(self._on_double_click)
    
    def _show_context_menu(self, pos):
        """Показ контекстного меню."""
        index = self.indexAt(pos)
        if not index.isValid():
            return
        
        row = index.row()
        part_number = self.model.get_part_number(row)
        
        if not part_number:
            return
        
        menu = QMenu(self)
        
        # Действия
        view_action = QAction("👁 Просмотреть детали", self)
        view_action.triggered.connect(lambda: self._show_details(part_number))
        menu.addAction(view_action)
        
        menu.addSeparator()
        
        # Меню смены статуса
        status_menu = menu.addMenu("🔄 Сменить этап")
        for stage_key, stage_config in config.stages.items():
            action = QAction(f"{stage_config.name}", self)
            action.triggered.connect(
                lambda checked, s=stage_key: self._change_stage(part_number.id, s)
            )
            status_menu.addAction(action)
        
        menu.addSeparator()
        
        replace_action = QAction("🔁 Заменить партномер", self)
        replace_action.triggered.connect(lambda: self._replace_part_number(part_number))
        menu.addAction(replace_action)
        
        delete_action = QAction("🗑 Удалить", self)
        delete_action.triggered.connect(lambda: self._delete_part_number(part_number))
        menu.addAction(delete_action)
        
        menu.exec(self.viewport().mapToGlobal(pos))
    
    def _on_double_click(self, index: QModelIndex):
        """Обработка двойного клика."""
        row = index.row()
        part_number = self.model.get_part_number(row)
        if part_number:
            self._show_details(part_number)
    
    def _show_details(self, part_number: PartNumber):
        """Показ деталей партномера."""
        dialog = PartNumberDetailsDialog(part_number, self.db_manager)
        dialog.exec()
    
    def _change_stage(self, part_number_id: int, new_stage: str):
        """Смена этапа партномера."""
        session = self.db_manager.get_session()
        try:
            tracking_service = TrackingService(session)
            success = tracking_service.change_stage(
                part_number_id=part_number_id,
                new_stage=new_stage,
                comment="Смена через контекстное меню"
            )
            
            if success:
                self.refresh()
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось сменить этап")
        
        finally:
            session.close()
    
    def _replace_part_number(self, part_number: PartNumber):
        """Замена партномера."""
        QMessageBox.information(self, "Замена", "Функция замены в разработке")
    
    def _delete_part_number(self, part_number: PartNumber):
        """Удаление партномера."""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Вы действительно хотите удалить партномер {part_number.part_number}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            session = self.db_manager.get_session()
            try:
                pn = session.query(PartNumber).get(part_number.id)
                if pn:
                    pn.deleted = True
                    pn.is_active = False
                    session.commit()
                    self.refresh()
            finally:
                session.close()
    
    def refresh(self):
        """Обновление таблицы."""
        self.model.refresh()


class PartNumberDetailsDialog(QDialog):
    """Диалог просмотра деталей партномера."""
    
    def __init__(self, part_number: PartNumber, db_manager: DatabaseManager):
        super().__init__()
        self.part_number = part_number
        self.db_manager = db_manager
        
        self.setWindowTitle(f"Детали: {part_number.part_number}")
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)
        
        self._setup_ui()
        self._load_data()
    
    def _setup_ui(self):
        """Настройка UI."""
        layout = QVBoxLayout(self)
        
        # Основная информация
        info_group = self._create_info_group()
        layout.addWidget(info_group)
        
        # История
        history_group = self._create_history_group()
        layout.addWidget(history_group)
        
        # Кнопки
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def _create_info_group(self):
        """Создание группы с информацией."""
        group = QGroupBox("Основная информация")
        layout = QVBoxLayout(group)
        
        self.info_label = QLabel()
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)
        
        return group
    
    def _create_history_group(self):
        """Создание группы с историей."""
        group = QGroupBox("История изменений")
        layout = QVBoxLayout(group)
        
        self.history_text = QTextEdit()
        self.history_text.setReadOnly(True)
        layout.addWidget(self.history_text)
        
        return group
    
    def _load_data(self):
        """Загрузка данных."""
        # Основная информация
        info_text = f"""
        <b>Партномер:</b> {self.part_number.part_number}<br>
        <b>Наименование:</b> {self.part_number.component_name or 'Не указано'}<br>
        <b>Производитель:</b> {self.part_number.manufacturer or 'Не указано'}<br>
        <b>Количество:</b> {self.part_number.quantity}<br>
        <b>Текущий этап:</b> {config.stages.get(self.part_number.current_stage, 
                                                 type('obj', (object,), {'name': self.part_number.current_stage})()).name}<br>
        <b>Дата создания:</b> {self.part_number.created_at.strftime('%d.%m.%Y %H:%M') if self.part_number.created_at else 'Не указано'}<br>
        <b>Последнее обновление:</b> {self.part_number.updated_at.strftime('%d.%m.%Y %H:%M') if self.part_number.updated_at else 'Не указано'}
        """
        self.info_label.setText(info_text)
        
        # История
        session = self.db_manager.get_session()
        try:
            history = session.query(PartNumberHistory).filter(
                PartNumberHistory.part_number_id == self.part_number.id
            ).order_by(PartNumberHistory.changed_at.desc()).all()
            
            history_html = "<table border='1' cellpadding='5'>"
            history_html += "<tr><th>Дата</th><th>Поле</th><th>Старое</th><th>Новое</th><th>Комментарий</th></tr>"
            
            for h in history:
                history_html += f"""
                <tr>
                    <td>{h.changed_at.strftime('%d.%m.%Y %H:%M')}</td>
                    <td>{h.field_name}</td>
                    <td>{h.old_value or '-'}</td>
                    <td>{h.new_value or '-'}</td>
                    <td>{h.comment or '-'}</td>
                </tr>
                """
            
            history_html += "</table>"
            self.history_text.setHtml(history_html)
        
        finally:
            session.close()
