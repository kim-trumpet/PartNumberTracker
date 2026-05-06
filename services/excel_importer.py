"""
Импорт данных из Excel файлов.
"""
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

from config import config
from models import Application, PartNumber
from database import DatabaseManager

logger = logging.getLogger(__name__)


class ExcelImporter:
    """Импортер данных из Excel."""
    
    # Соответствие колонок Excel и полей модели
    COLUMN_MAPPING = {
        "№": "row_number",
        "Наименование РЭИ": "component_name",
        "Партномер": "part_number",
        "Производитель": "manufacturer",
        "Количество": "quantity",
        "Желаемая дата поставки": "desired_delivery_date",
        "Таргет цена": "target_price",
        "Валюта": "currency",
        "Особые требования": "special_requirements",
    }
    
    def __init__(self, db_manager: DatabaseManager = None):
        """
        Инициализация импортера.
        
        Args:
            db_manager: Менеджер базы данных
        """
        self.db_manager = db_manager or DatabaseManager()
    
    def import_from_excel(self, file_path: Path, application_number: str = None) -> Dict[str, Any]:
        """
        Импорт заявки из Excel файла.
        
        Args:
            file_path: Путь к Excel файлу
            application_number: Номер заявки (если None, генерируется автоматически)
            
        Returns:
            Dict с информацией об импорте
        """
        result = {
            "success": False,
            "application_id": None,
            "part_numbers_imported": 0,
            "errors": [],
            "warnings": []
        }
        
        try:
            # Чтение Excel файла
            logger.info(f"Чтение файла: {file_path}")
            
            # Читаем первый лист
            df = pd.read_excel(file_path, sheet_name=0)
            
            # Проверка на пустой файл
            if df.empty:
                result["errors"].append("Файл пустой")
                return result
            
            # Переименование колонок согласно маппингу
            df.rename(columns=self.COLUMN_MAPPING, inplace=True)
            
            # Создание или получение сессии БД
            session = self.db_manager.get_session()
            
            try:
                # Создание заявки
                application = Application(
                    application_number=application_number or f"APP-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                    customer="Импорт из Excel",  # Можно парсить из файла
                    status="new",
                    created_at=datetime.now()
                )
                
                session.add(application)
                session.flush()  # Получаем ID заявки
                
                # Импорт партномеров - подготовка данных для bulk insert
                part_numbers_to_add = []
                for idx, row in df.iterrows():
                    try:
                        part_number = self._create_part_number(row, application.id)
                        part_numbers_to_add.append(part_number)
                    except Exception as e:
                        error_msg = f"Строка {idx + 2}: {str(e)}"
                        result["errors"].append(error_msg)
                        logger.error(error_msg)
                
                # Bulk insert для производительности
                if part_numbers_to_add:
                    session.bulk_save_objects(part_numbers_to_add)
                
                # Фиксация изменений
                session.commit()
                
                result["success"] = True
                result["application_id"] = application.id
                result["part_numbers_imported"] = len(part_numbers_to_add)
                
                logger.info(f"Импортировано {len(part_numbers_to_add)} партномеров")
                
            except Exception as e:
                session.rollback()
                result["errors"].append(f"Ошибка БД: {str(e)}")
                raise
            finally:
                session.close()
                
        except Exception as e:
            result["errors"].append(f"Ошибка чтения файла: {str(e)}")
            logger.error(f"Ошибка импорта: {e}")
        
        return result
    
    def _create_part_number(self, row: pd.Series, application_id: int) -> PartNumber:
        """
        Создание объекта PartNumber из строки Excel.
        
        Args:
            row: Строка DataFrame
            application_id: ID заявки
            
        Returns:
            PartNumber: Объект партномера
        """
        # Обработка даты
        desired_date = None
        if pd.notna(row.get("desired_delivery_date")):
            try:
                if isinstance(row["desired_delivery_date"], datetime):
                    desired_date = row["desired_delivery_date"]
                else:
                    desired_date = datetime.strptime(str(row["desired_delivery_date"]), "%d.%m.%Y")
            except:
                pass
        
        # Обработка цены
        target_price = None
        if pd.notna(row.get("target_price")):
            try:
                target_price = float(str(row["target_price"]).replace(",", ".").replace(" ", ""))
            except:
                pass
        
        # Создание объекта
        return PartNumber(
            application_id=application_id,
            row_number=int(row.get("row_number", 0)) if pd.notna(row.get("row_number")) else 0,
            component_name=str(row.get("component_name", "")) if pd.notna(row.get("component_name")) else "",
            part_number=str(row.get("part_number", "")).strip(),
            manufacturer=str(row.get("manufacturer", "")) if pd.notna(row.get("manufacturer")) else "",
            quantity=int(row.get("quantity", 1)) if pd.notna(row.get("quantity")) else 1,
            desired_delivery_date=desired_date,
            target_price=target_price,
            currency=str(row.get("currency", "RUB")) if pd.notna(row.get("currency")) else "RUB",
            special_requirements=str(row.get("special_requirements", "")) if pd.notna(row.get("special_requirements")) else "",
            current_stage="new",
            stage_changed_at=datetime.now(),
            created_at=datetime.now()
        )
    
    def validate_excel_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Валидация Excel файла перед импортом.
        
        Args:
            file_path: Путь к файлу
            
        Returns:
            Dict с результатами валидации
        """
        result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "row_count": 0
        }
        
        try:
            df = pd.read_excel(file_path, sheet_name=0)
            
            if df.empty:
                result["valid"] = False
                result["errors"].append("Файл пустой")
                return result
            
            result["row_count"] = len(df)
            
            # Проверка обязательных колонок
            required_columns = ["Партномер"]
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                result["valid"] = False
                result["errors"].append(f"Отсутствуют обязательные колонки: {', '.join(missing_columns)}")
            
            # Проверка на пустые партномера
            if "Партномер" in df.columns:
                empty_pn = df["Партномер"].isna().sum()
                if empty_pn > 0:
                    result["warnings"].append(f"Найдено {empty_pn} строк без партномера")
            
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Ошибка чтения файла: {str(e)}")
        
        return result
