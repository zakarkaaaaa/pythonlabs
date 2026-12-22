"""Общие фикстуры и фабрики для набора тестов лабораторной работы."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from lab.models import Student


@pytest.fixture
def sample_students() -> list[Student]:
    """Предоставляет стандартный набор студентов с различным количеством и значениями оценок."""
    return [
        Student(1, "Иванов Иван", [85, 90, 95]),        # ср. балл: 90.0
        Student(2, "Петров Петр", [70, 80]),            # ср. балл: 75.0
        Student(3, "Сидоров Сидор", []),                # ср. балл: 0.0 (нет оценок)
        Student(4, "Алексеева Анна", [100]),            # ср. балл: 100.0 (одна максимальная оценка)
        Student(5, "Борисов Борис", [60, 65, 70, 75]),  # ср. балл: 67.5
    ]


@pytest.fixture
def sample_students_ties() -> list[Student]:
    """Предоставляет студентов с одинаковым средним баллом для проверки вторичной сортировки."""
    return [
        Student(10, "Яковлев Яков", [80, 80]),
        Student(11, "Абрамов Абрам", [80, 80]),
        Student(12, "Михайлов Михаил", [80, 80]),
    ]


@pytest.fixture
def boundary_students() -> list[Student]:
    """Предоставляет граничные случаи студентов с пустыми, минимальными и максимальными оценками."""
    return [
        Student(20, "Ноль Оценок", []),
        Student(21, "Минимум Балл", [0, 0]),
        Student(22, "Максимум Балл", [100, 100, 100]),
        Student(23, "Одиночная Оценка", [50]),
    ]


@pytest.fixture
def single_student() -> Student:
    """Предоставляет один экземпляр студента."""
    return Student(1, "Иванов Иван", [85, 90])


@pytest.fixture
def temp_csv_factory(tmp_path: Path) -> Callable[[str, str], Path]:
    """Вспомогательная фабрика для создания временных тестовых CSV-файлов."""
    def _create(filename: str, content: str) -> Path:
        file_path = tmp_path / filename
        file_path.write_text(content, encoding="utf-8")
        return file_path
    return _create


@pytest.fixture
def valid_csv_header_path(temp_csv_factory: Callable[[str, str], Path]) -> Path:
    """Возвращает путь к корректному CSV-файлу со строкой заголовка и выровненными столбцами."""
    content = (
        "id,name,grade_1,grade_2,grade_3\n"
        "1,Иванов Иван,85,90,95\n"
        "2,Петров Петр,70,80,\n"
        "3,Сидоров Сидор,,,\n"
    )
    return temp_csv_factory("with_header.csv", content)


@pytest.fixture
def valid_csv_no_header_path(temp_csv_factory: Callable[[str, str], Path]) -> Path:
    """Возвращает путь к корректному CSV-файлу без строки заголовка."""
    content = (
        "1,Иванов Иван,85,90,95\n"
        "2,Петров Петр,70,80\n"
        "3,Сидоров Сидор\n"
    )
    return temp_csv_factory("no_header.csv", content)


@pytest.fixture
def corrupted_csv_path(temp_csv_factory: Callable[[str, str], Path]) -> Path:
    """Возвращает путь к CSV-файлу с некорректным нечисловым ID."""
    content = (
        "id,name,grade_1\n"
        "1,Иванов Иван,90\n"
        "invalid_id,Петров Петр,80\n"
    )
    return temp_csv_factory("corrupted.csv", content)


@pytest.fixture
def empty_csv_path(temp_csv_factory: Callable[[str, str], Path]) -> Path:
    """Возвращает путь к пустому 0-байтовому CSV-файлу."""
    return temp_csv_factory("empty.csv", "")
