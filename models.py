"""
Модели данных для системы трекинга партномеров.
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Text, Boolean, Index
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Application(Base):
    """Заявка (группа партномеров)."""
    __tablename__ = "applications"
    
    id = Column(Integer, primary_key=True)
    application_number = Column(String(50), nullable=False, index=True)  # Номер заявки
    created_at = Column(DateTime, default=datetime.now, index=True)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    customer = Column(String(200))  # Заказчик
    status = Column(String(50), default="new", index=True)
    
    # Связи
    part_numbers = relationship("PartNumber", back_populates="application", cascade="all, delete-orphan", lazy="select")
    history = relationship("ApplicationHistory", back_populates="application", cascade="all, delete-orphan", lazy="select")
    
    # Индексы
    __table_args__ = (
        Index('idx_application_number', 'application_number'),
        Index('idx_application_status', 'status'),
        Index('idx_application_created_at', 'created_at'),
    )


class PartNumber(Base):
    """Партномер (электронный компонент)."""
    __tablename__ = "part_numbers"
    
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False, index=True)
    
    # Основная информация из Excel
    row_number = Column(Integer)  # № п/п
    component_name = Column(String(200))  # Наименование РЭИ
    part_number = Column(String(100), nullable=False, index=True)  # Партномер
    manufacturer = Column(String(200), index=True)  # Производитель
    quantity = Column(Integer, default=1)  # Количество
    desired_delivery_date = Column(DateTime)  # Желаемая дата поставки
    target_price = Column(Float)  # Тarget цена
    currency = Column(String(10), default="RUB")
    special_requirements = Column(Text)  # Особые требования
    
    # Трекинг
    current_stage = Column(String(50), default="new", index=True)
    stage_changed_at = Column(DateTime, default=datetime.now, index=True)
    stage_history = Column(Text)  # JSON история переходов
    
    # Данные из 1C (будущая интеграция)
    quote_price = Column(Float)  # Цена по квоте
    quote_currency = Column(String(10))
    supplier = Column(String(200), index=True)  # Поставщик
    account_number = Column(String(100))  # Номер счета
    account_date = Column(DateTime)  # Дата счета
    delivery_date_actual = Column(DateTime)  # Фактическая дата поставки
    
    # Статусы
    is_active = Column(Boolean, default=True, index=True)
    is_replaced = Column(Boolean, default=False)  # Заменен на другой
    replaced_by = Column(Integer, ForeignKey("part_numbers.id"))  # ID нового партномера
    deleted = Column(Boolean, default=False, index=True)  # Логическое удаление
    
    # Временные метки
    created_at = Column(DateTime, default=datetime.now, index=True)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Связи
    application = relationship("Application", back_populates="part_numbers", lazy="select")
    history = relationship("PartNumberHistory", back_populates="part_number", cascade="all, delete-orphan", lazy="select")
    
    # Индексы для ускорения поиска
    __table_args__ = (
        Index('idx_part_number_value', 'part_number'),
        Index('idx_current_stage', 'current_stage'),
        Index('idx_application_id', 'application_id'),
        Index('idx_is_active', 'is_active'),
        Index('idx_deleted', 'deleted'),
        Index('idx_created_at', 'created_at'),
        Index('idx_stage_changed_at', 'stage_changed_at'),
    )
    
    def __repr__(self):
        return f"<PartNumber {self.part_number} ({self.current_stage})>"


class PartNumberHistory(Base):
    """История изменений партномера."""
    __tablename__ = "part_number_history"
    
    id = Column(Integer, primary_key=True)
    part_number_id = Column(Integer, ForeignKey("part_numbers.id"), nullable=False, index=True)
    changed_at = Column(DateTime, default=datetime.now, index=True)
    changed_by = Column(String(100), default="system")  # Кто изменил
    
    # Что изменилось
    field_name = Column(String(100), index=True)  # Поле
    old_value = Column(Text)  # Старое значение
    new_value = Column(Text)  # Новое значение
    change_type = Column(String(50), index=True)  # type: create, update, stage_change, replace, delete
    
    comment = Column(Text)  # Комментарий
    
    # Связи
    part_number = relationship("PartNumber", back_populates="history", lazy="select")
    
    # Индексы для ускорения поиска
    __table_args__ = (
        Index('idx_part_number_history', 'part_number_id'),
        Index('idx_changed_at', 'changed_at'),
        Index('idx_change_type', 'change_type'),
    )


class ApplicationHistory(Base):
    """История изменений заявки."""
    __tablename__ = "application_history"
    
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False, index=True)
    changed_at = Column(DateTime, default=datetime.now, index=True)
    changed_by = Column(String(100), default="system")
    
    field_name = Column(String(100), index=True)
    old_value = Column(Text)
    new_value = Column(Text)
    change_type = Column(String(50), index=True)
    comment = Column(Text)
    
    # Связи
    application = relationship("Application", back_populates="history", lazy="select")
    
    # Индексы для ускорения поиска
    __table_args__ = (
        Index('idx_application_history', 'application_id'),
        Index('idx_app_changed_at', 'changed_at'),
    )


class Notification(Base):
    """Уведомления о просрочках."""
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True)
    part_number_id = Column(Integer, ForeignKey("part_numbers.id"), index=True)
    created_at = Column(DateTime, default=datetime.now, index=True)
    read = Column(Boolean, default=False, index=True)
    
    notification_type = Column(String(50), index=True)  # overdue, warning, info
    message = Column(Text, nullable=False)
    stage = Column(String(50), index=True)
    days_overdue = Column(Integer)
    
    # Индексы для ускорения поиска
    __table_args__ = (
        Index('idx_notification_part_number', 'part_number_id'),
        Index('idx_notification_read', 'read'),
        Index('idx_notification_created_at', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Notification {self.notification_type}: {self.message[:50]}>"