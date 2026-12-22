"""Модульные тесты для доменных моделей студентов и валидации."""

from __future__ import annotations

import pytest

from lab.errors import ValidationError
from lab.models import Student


def test_student_valid_initialization() -> None:
    """Тест корректного создания экземпляра с валидными данными."""
    student = Student(student_id=1, name="Иванов Иван", grades=[80, 90, 100])
    assert student.id == 1
    assert student.name == "Иванов Иван"
    assert student.grades == [80, 90, 100]
    assert student.average == 90.0


def test_student_positional_args() -> None:
    """Тест создания экземпляра с позиционными аргументами."""
    student = Student(2, "Петров Петр", [70, 80])
    assert student.id == 2
    assert student.name == "Петров Петр"
    assert student.grades == [70, 80]
    assert student.average == 75.0


def test_student_empty_grades() -> None:
    """Тест того, что средний балл равен 0.0 при пустом списке оценок."""
    student = Student(3, "Сидоров Сидор", [])
    assert student.id == 3
    assert student.grades == []
    assert student.average == 0.0

    student_none = Student(4, "Ковалев Денис", None)
    assert student_none.grades == []
    assert student_none.average == 0.0


def test_student_grades_encapsulation() -> None:
    """Тест того, что изменение возвращенного списка оценок не меняет внутреннее состояние."""
    student = Student(5, "Смирнов Алексей", [90, 95])
    grades_copy = student.grades
    grades_copy.append(100)
    assert student.grades == [90, 95]


@pytest.mark.parametrize("invalid_id", [0, -1, -99, "1", 1.5, True, False, None])
def test_student_invalid_id(invalid_id: object) -> None:
    """Тест того, что неверные типы или значения ID вызывают ValidationError."""
    with pytest.raises(ValidationError):
        Student(student_id=invalid_id, name="Тест", grades=[80])  # type: ignore[arg-type]


@pytest.mark.parametrize("invalid_name", ["", "   ", None, 123, True])
def test_student_invalid_name(invalid_name: object) -> None:
    """Тест того, что неверное или пустое имя вызывает ValidationError."""
    with pytest.raises(ValidationError):
        Student(student_id=1, name=invalid_name, grades=[80])  # type: ignore[arg-type]


@pytest.mark.parametrize("invalid_grades", [
    [-1],
    [101],
    [80, 120],
    ["80"],
    [80, "90"],
    [80.5],
    [True],
    [False],
    "not a list",
])
def test_student_invalid_grades(invalid_grades: object) -> None:
    """Тест того, что оценки вне диапазона [0..100] или нецелочисленные типы вызывают ValidationError."""
    with pytest.raises(ValidationError):
        Student(student_id=1, name="Тест", grades=invalid_grades)  # type: ignore[arg-type]


def test_student_equality_and_repr() -> None:
    """Тест методов __eq__, __repr__ и to_dict."""
    s1 = Student(10, "Анна", [90, 95])
    s2 = Student(10, "Анна", [90, 95])
    s3 = Student(11, "Анна", [90, 95])

    assert s1 == s2
    assert s1 != s3
    assert s1 != "not a student"
    assert "Student(id=10, name='Анна'" in repr(s1)
    assert str(s1).startswith("ID:  10")

    d = s1.to_dict()
    assert d == {"id": 10, "name": "Анна", "grades": [90, 95], "average": 92.5}
