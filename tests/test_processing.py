"""Модульные тесты для бизнес-логики, сортировки и расчета статистики."""

from __future__ import annotations

import pytest

from lab.errors import DuplicateStudentIdError, StudentNotFoundError, ValidationError
from lab.models import Student
from lab.processing import (
    add_student,
    calculate_advanced_stats,
    calculate_stats,
    filter_students,
    find_student_by_id,
    remove_student,
    sort_students,
    update_student,
    update_student_grades,
)


def test_add_student(sample_students: list[Student]) -> None:
    """Тест добавления нового уникального студента в коллекцию."""
    new_s = Student(99, "Новый Студент", [100, 95])
    updated = add_student(sample_students, new_s)
    assert len(updated) == len(sample_students) + 1
    assert find_student_by_id(updated, 99) == new_s


def test_add_student_duplicate_id(sample_students: list[Student]) -> None:
    """Тест того, что добавление студента с существующим ID вызывает DuplicateStudentIdError."""
    duplicate = Student(1, "Клон Иванова", [50])
    with pytest.raises(DuplicateStudentIdError):
        add_student(sample_students, duplicate)


def test_remove_student(sample_students: list[Student]) -> None:
    """Тест удаления существующего студента по ID."""
    updated = remove_student(sample_students, student_id=2)
    assert len(updated) == len(sample_students) - 1
    with pytest.raises(StudentNotFoundError):
        find_student_by_id(updated, 2)


def test_remove_student_not_found(sample_students: list[Student]) -> None:
    """Тест того, что удаление несуществующего студента вызывает StudentNotFoundError."""
    with pytest.raises(StudentNotFoundError):
        remove_student(sample_students, student_id=999)


def test_update_student(sample_students: list[Student]) -> None:
    """Тест обновления имени и оценок студента."""
    updated = update_student(sample_students, student_id=1, name="Иванов И.И.", grades=[90, 95, 100])
    s = find_student_by_id(updated, 1)
    assert s.name == "Иванов И.И."
    assert s.grades == [90, 95, 100]
    assert s.average == 95.0


def test_update_student_grades(sample_students: list[Student]) -> None:
    """Тест точечного обновления оценок студента."""
    updated = update_student_grades(sample_students, student_id=3, new_grades=[80, 85])
    s = find_student_by_id(updated, 3)
    assert s.grades == [80, 85]
    assert s.average == 82.5


def test_update_student_not_found(sample_students: list[Student]) -> None:
    """Тест того, что обновление несуществующего студента вызывает StudentNotFoundError."""
    with pytest.raises(StudentNotFoundError):
        update_student(sample_students, student_id=999, name="Тест")


def test_sort_students_by_avg(sample_students: list[Student]) -> None:
    """Тест сортировки по убыванию среднего балла."""
    sorted_s = sort_students(sample_students, by="avg")
    averages = [s.average for s in sorted_s]
    assert averages == sorted(averages, reverse=True)


def test_sort_students_by_avg_ties(sample_students_ties: list[Student]) -> None:
    """Тест устойчивой сортировки по имени при одинаковых средних баллах."""
    sorted_s = sort_students(sample_students_ties, by="avg")
    names = [s.name for s in sorted_s]
    assert names == ["Абрамов Абрам", "Михайлов Михаил", "Яковлев Яков"]


def test_sort_students_by_name(sample_students: list[Student]) -> None:
    """Тест сортировки по возрастанию имени."""
    sorted_s = sort_students(sample_students, by="name")
    names = [s.name.lower() for s in sorted_s]
    assert names == sorted(names)


def test_sort_students_by_id(sample_students: list[Student]) -> None:
    """Тест сортировки по возрастанию числового ID."""
    sorted_s = sort_students(sample_students, by="id")
    ids = [s.id for s in sorted_s]
    assert ids == sorted(ids)


def test_sort_students_invalid_criteria(sample_students: list[Student]) -> None:
    """Тест того, что некорректный критерий сортировки вызывает ValidationError."""
    with pytest.raises(ValidationError):
        sort_students(sample_students, by="unknown_criterion")


def test_filter_students(sample_students: list[Student]) -> None:
    """Тест фильтрации по диапазону среднего балла и подстроке в имени."""
    high_performers = filter_students(sample_students, min_avg=80.0)
    assert all(s.average >= 80.0 for s in high_performers)

    low_performers = filter_students(sample_students, max_avg=70.0)
    assert all(s.average <= 70.0 for s in low_performers)

    by_name = filter_students(sample_students, name_query="Анна")
    assert len(by_name) == 1
    assert by_name[0].name == "Алексеева Анна"


def test_calculate_stats_empty() -> None:
    """Тест расчета статистики для пустой коллекции студентов."""
    stats = calculate_stats([])
    assert stats["count"] == 0
    assert stats["overall_avg"] == 0.0
    assert stats["best_students"] == []
    assert stats["worst_students"] == []


def test_calculate_stats(sample_students: list[Student]) -> None:
    """Тест расчета базовой статистики."""
    stats = calculate_stats(sample_students)
    assert stats["count"] == 5
    # Все оценки: 85, 90, 95 (270) + 70, 80 (150) + 100 (100) + 60, 65, 70, 75 (270) = 790 / 10 = 79.0
    assert stats["overall_avg"] == 79.0
    assert [s.id for s in stats["best_students"]] == [4]  # Алексеева Анна (100.0)
    assert [s.id for s in stats["worst_students"]] == [3]  # Сидоров Сидор (0.0)


def test_calculate_advanced_stats(sample_students: list[Student]) -> None:
    """Тест расчета расширенной статистики (медиана, мода, распределение)."""
    stats = calculate_advanced_stats(sample_students)
    assert stats["count"] == 5
    assert "median_avg" in stats
    assert "mode_grades" in stats
    assert "grade_distribution" in stats
    assert stats["grade_distribution"]["90-100 (Отлично)"] > 0
