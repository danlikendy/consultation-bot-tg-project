"""Типы и таксономия запросов (п. 1.2.1 ТЗ)."""
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class RequestType(str, Enum):
    """Тип запроса пользователя."""
    INFORMING = "informing"           # информирование
    NORM_INTERPRETATION = "norm_interpretation"  # интерпретация нормы
    ACTION_ALGORITHM = "action_algorithm"       # алгоритм действий
    DOCUMENT_PREP = "document_prep"   # подготовка документа
    RISK_ASSESSMENT = "risk_assessment"  # оценка рисков


class RiskLevel(str, Enum):
    """Уровень риска запроса/ответа."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ResponseStrategy(str, Enum):
    """Стратегия ответа (риск-маршрутизация)."""
    ANSWER = "answer"           # информационный ответ с источниками
    ANSWER_WITH_DISCLAIMER = "answer_with_disclaimer"  # ответ + дисклеймер
    REQUEST_CLARIFICATION = "request_clarification"   # запрос уточнений
    REFUSAL = "refusal"         # отказ (недостаточно данных)
    ESCALATION = "escalation"   # эскалация к юристу


class RequestContext(BaseModel):
    """Контекст обработанного запроса."""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    raw_text: str = ""
    request_type: RequestType = RequestType.INFORMING
    risk_level: RiskLevel = RiskLevel.LOW
    chosen_strategy: ResponseStrategy = ResponseStrategy.ANSWER
    refusal_reason: Optional[str] = None
    escalation_reason: Optional[str] = None
