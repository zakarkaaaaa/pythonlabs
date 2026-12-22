"""Иерархия исключений для пакета управления студентами."""

from __future__ import annotations


class StudentAppError(Exception):
    """Базовое исключение для всех доменных и операционных ошибок в пакете lab."""


class ValidationError(StudentAppError):
    """Вызывается, когда данные не соответствуют ограничениям модели или валидации."""


class StudentNotFoundError(StudentAppError):
    """Вызывается, когда запрошенный ID студента не найден в коллекции."""


class DuplicateStudentIdError(StudentAppError):
    """Вызывается при попытке добавить студента с уже существующим ID."""


class CSVFormatError(StudentAppError):
    """Вызывается, если CSV-файл имеет некорректную структуру, пропущенные столбцы или неверные значения."""


class FileOperationError(StudentAppError):
    """Вызывается при ошибках чтения, записи файла или доступа."""


__all__ = [
    "CSVFormatError",
    "DuplicateStudentIdError",
    "FileOperationError",
    "StudentAppError",
    "StudentNotFoundError",
    "ValidationError",
]
