"""
Сервис трекинга статусов партномеров.
"""
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from sqlalchemy import func

from models import PartNumber, PartNumberHistory, Notification
from config import config, StageConfig
from database import Session

logger = logging.getLogger(__name__)


class TrackingService:
    """Сервис управления статусами и трекингом."""
    
    def __init__(self, session: Session):
        """
        Инициализация сервиса.
        
        Args:
            session: Сессия базы данных
        """
        self.session = session
        self.stages = config.stages
    
    def change_stage(self, part_number_id: int, new_stage: str, 
                     comment: str = "", user: str = "system") -> bool:
        """
        Изменение этапа партномера.
        
        Args:
            part_number_id: ID партномера
            new_stage: Новый этап
            comment: Комментарий к изменению
            user: Пользователь, внесший изменение
            
        Returns:
            bool: Успешность операции
        """
        try:
            # Проверка существования этапа
            if new_stage not in self.stages:
                logger.error(f"Неизвестный этап: {new_stage}")
                return False
            
            # Получение партномера
            part_number = self.session.query(PartNumber).get(part_number_id)
            if not part_number:
                logger.error(f"Партномер не найден: {part_number_id}")
                return False
            
            old_stage = part_number.current_stage
            
            # Обновление этапа
            part_number.current_stage = new_stage
            part_number.stage_changed_at = datetime.now()
            
            # Добавление в историю
            history = PartNumberHistory(
                part_number_id=part_number_id,
                changed_at=datetime.now(),
                changed_by=user,
                field_name="current_stage",
                old_value=old_stage,
                new_value=new_stage,
                change_type="stage_change",
                comment=comment
            )
            self.session.add(history)
            
            # Обновление истории в JSON формате
            self._update_stage_history(part_number, old_stage, new_stage, comment)
            
            self.session.commit()
            
            logger.info(f"Партномер {part_number.part_number}: {old_stage} -> {new_stage}")
            return True
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Ошибка смены этапа: {e}")
            return False
    
    def _update_stage_history(self, part_number: PartNumber, old_stage: str, 
                              new_stage: str, comment: str):
        """Обновление JSON истории этапов."""
        try:
            history_data = json.loads(part_number.stage_history) if part_number.stage_history else []
            
            history_data.append({
                "timestamp": datetime.now().isoformat(),
                "from_stage": old_stage,
                "to_stage": new_stage,
                "comment": comment
            })
            
            part_number.stage_history = json.dumps(history_data, ensure_ascii=False)
            
        except Exception as e:
            logger.error(f"Ошибка обновления JSON истории: {e}")
    
    def get_stage_info(self, stage_name: str) -> Optional[StageConfig]:
        """
        Получение информации об этапе.
        
        Args:
            stage_name: Название этапа
            
        Returns:
            StageConfig или None
        """
        return self.stages.get(stage_name)
    
    def check_overdue(self) -> List[Notification]:
        """
        Проверка на просроченные этапы.
        
        Returns:
            List[Notification]: Список уведомлений о просрочках
        """
        notifications = []
        current_time = datetime.now()
        
        try:
            # Получение всех активных партномеров
            part_numbers = self.session.query(PartNumber).filter(
                PartNumber.is_active == True,
                PartNumber.deleted == False,
                PartNumber.current_stage.notin_(["completed", "cancelled"])
            ).all()
            
            for pn in part_numbers:
                stage_config = self.stages.get(pn.current_stage)
                if not stage_config or stage_config.time_limit_days == 0:
                    continue
                
                # Расчет времени на этапе
                time_on_stage = current_time - pn.stage_changed_at
                days_on_stage = time_on_stage.days
                
                if days_on_stage > stage_config.time_limit_days:
                    days_overdue = days_on_stage - stage_config.time_limit_days
                    
                    # Создание уведомления
                    notification = Notification(
                        part_number_id=pn.id,
                        notification_type="overdue",
                        message=f"Партномер {pn.part_number} находится на этапе "
                                f"'{stage_config.name}' {days_overdue} дн. сверх лимита",
                        stage=pn.current_stage,
                        days_overdue=days_overdue,
                        created_at=current_time
                    )
                    notifications.append(notification)
                    self.session.add(notification)
            
            self.session.commit()
            
        except Exception as e:
            logger.error(f"Ошибка проверки просрочек: {e}")
            self.session.rollback()
        
        return notifications
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Получение статистики по этапам.
        
        Returns:
            Dict со статистикой
        """
        stats = {
            "total": 0,
            "by_stage": {},
            "overdue_count": 0
        }
        
        try:
            # Общее количество
            stats["total"] = self.session.query(PartNumber).filter(
                PartNumber.is_active == True,
                PartNumber.deleted == False
            ).count()
            
            # По этапам
            stage_counts = self.session.query(
                PartNumber.current_stage,
                func.count(PartNumber.id)
            ).filter(
                PartNumber.is_active == True,
                PartNumber.deleted == False
            ).group_by(PartNumber.current_stage).all()
            
            for stage, count in stage_counts:
                stage_name = self.stages.get(stage, StageConfig(stage, 0, 0)).name
                stats["by_stage"][stage] = {
                    "name": stage_name,
                    "count": count
                }
            
            # Просроченные
            current_time = datetime.now()
            for stage_name, stage_config in self.stages.items():
                if stage_config.time_limit_days == 0:
                    continue
                
                cutoff_date = current_time - timedelta(days=stage_config.time_limit_days)
                
                overdue_count = self.session.query(PartNumber).filter(
                    PartNumber.current_stage == stage_name,
                    PartNumber.is_active == True,
                    PartNumber.deleted == False,
                    PartNumber.stage_changed_at < cutoff_date
                ).count()
                
                stats["overdue_count"] += overdue_count
                if stage_name in stats["by_stage"]:
                    stats["by_stage"][stage_name]["overdue"] = overdue_count
            
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
        
        return stats
    
    def get_part_numbers_by_stage(self, stage: str = None) -> List[PartNumber]:
        """
        Получение партномеров по этапу.
        
        Args:
            stage: Название этапа (None для всех)
            
        Returns:
            List[PartNumber]: Список партномеров
        """
        query = self.session.query(PartNumber).filter(
            PartNumber.is_active == True,
            PartNumber.deleted == False
        )
        
        if stage:
            query = query.filter(PartNumber.current_stage == stage)
        
        return query.order_by(PartNumber.updated_at.desc()).all()
