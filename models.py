"""
Модели данных для системы трекинга партномеров.
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Application(Base):
    """Заявка (группа партномеров)."""
    __tablename__ = "applications"
    
    id = Column(Integer, primary_key=True)
    application_number = Column(String(50), nullable=False)  # Номер заявки
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    customer = Column(String(200))  # Заказчик
    status = Column(String(50), default="new")
    
    # Связи
    part_numbers = relationship("PartNumber", back_populates="application", cascade="all, delete-orphan")
    history = relationship("ApplicationHistory", back_populates="application", cascade="all, delete-orphan")


class PartNumber(Base):
    """Партномер (электронный компонент)."""
    __tablename__ = "part_numbers"
    
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    
    # Основная информация из Excel
    row_number = Column(Integer)  # № п/п
    component_name = Column(String(200))  # Наименование РЭИ
    part_number = Column(String(100), nullable=False)  # Партномер
    manufacturer = Column(String(200))  # Производитель
    quantity = Column(Integer, default=1)  # Количество
    desired_delivery_date = Column(DateTime)  # Желаемая дата поставки
    target_price = Column(Float)  # Тarget цена
    currency = Column(String(10), default="RUB")
    special_requirements = Column(Text)  # Особые требования
    
    # Трекинг
    current_stage = Column(String(50), default="new")
    stage_changed_at = Column(DateTime, default=datetime.now)
    stage_history = Column(Text)  # JSON история переходов
    
    # Данные из 1C (будущая интеграция)
    quote_price = Column(Float)  # Цена по квоте
    quote_currency = Column(String(10))
    supplier = Column(String(200))  # Поставщик
    account_number = Column(String(100))  # Номер счета
    account_date = Column(DateTime)  # Дата счета
    delivery_date_actual = Column(DateTime)  # Фактическая дата поставки
    
    # Статусы
    is_active = Column(Boolean, default=True)
    is_replaced = Column(Boolean, default=False)  # Заменен на другой
    replaced_by = Column(Integer, ForeignKey("part_numbers.id"))  # ID нового партномера
    deleted = Column(Boolean, default=False)  # Логическое удаление
    
    # Временные метки
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Связи
    application = relationship("Application", back_populates="part_numbers")
    history = relationship("PartNumberHistory", back_populates="part_number", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<PartNumber {self.part_number} ({self.current_stage})>"


class PartNumberHistory(Base):
    """История изменений партномера."""
    __tablename__ = "part_number_history"
    
    id = Column(Integer, primary_key=True)
    part_number_id = Column(Integer, ForeignKey("part_numbers.id"), nullable=False)
    changed_at = Column(DateTime, default=datetime.now)
    changed_by = Column(String(100), default="system")  # Кто изменил
    
    # Что изменилось
    field_name = Column(String(100))  # Поле
    old_value = Column(Text)  # Старое значение
    new_value = Column(Text)  # Новое значение
    change_type = Column(String(50))  # type: create, update, stage_change, replace, delete
    
    comment = Column(Text)  # Комментарий
    
    # Связи
    part_number = relationship("PartNumber", back_populates="history")


class ApplicationHistory(Base):
    """История изменений заявки."""
    __tablename__ = "application_history"
    
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    changed_at = Column(DateTime, default=datetime.now)
    changed_by = Column(String(100), default="system")
    
    field_name = Column(String(100))
    old_value = Column(Text)
    new_value = Column(Text)
    change_type = Column(String(50))
    comment = Column(Text)
    
    # Связи
    application = relationship("Application", back_populates="history")


class Notification(Base):
    """Уведомления о просрочках."""
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True)
    part_number_id = Column(Integer, ForeignKey("part_numbers.id"))
    created_at = Column(DateTime, default=datetime.now)
    read = Column(Boolean, default=False)
    
    notification_type = Column(String(50))  # overdue, warning, info
    message = Column(Text, nullable=False)
    stage = Column(String(50))
    days_overdue = Column(Integer)
    
    def __repr__(self):
        return f"<Notification {self.notification_type}: {self.message[:50]}>"