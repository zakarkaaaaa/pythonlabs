"""Бизнес-логика и обработка записей студентов."""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from typing import Any

from lab.errors import DuplicateStudentIdError, StudentNotFoundError, ValidationError
from lab.models import Student


def add_student(students: Sequence[Student], new_student: Student) -> list[Student]:
    """Добавить студента в список. Возвращает новый список.

    Raises:
        DuplicateStudentIdError: Если студент с таким ID уже существует.
    """
    if any(s.id == new_student.id for s in students):
        raise DuplicateStudentIdError(
            f"Студент с ID {new_student.id} уже существует в базе данных."
        )
    return [*students, new_student]


def remove_student(students: Sequence[Student], student_id: int) -> list[Student]:
    """Удалить студента по ID. Возвращает новый список.

    Raises:
        StudentNotFoundError: Если студент с указанным ID отсутствует.
    """
    found = False
    result: list[Student] = []
    for s in students:
        if s.id == student_id:
            found = True
        else:
            result.append(s)

    if not found:
        raise StudentNotFoundError(f"Студент с ID {student_id} не найден.")
    return result


def find_student_by_id(students: Sequence[Student], student_id: int) -> Student:
    """Найти студента по числовому идентификатору.

    Raises:
        StudentNotFoundError: Если студент с указанным ID отсутствует.
    """
    for s in students:
        if s.id == student_id:
            return s
    raise StudentNotFoundError(f"Студент с ID {student_id} не найден.")


def update_student(
    students: Sequence[Student],
    student_id: int,
    name: str | None = None,
    grades: Sequence[int] | None = None,
) -> list[Student]:
    """Обновить ФИО и/или оценки студента по ID. Возвращает новый список.

    Raises:
        StudentNotFoundError: Если студент с указанным ID отсутствует.
        ValidationError: При некорректных новых данных.
    """
    target = find_student_by_id(students, student_id)
    new_name = name if name is not None else target.name
    new_grades = grades if grades is not None else target.grades
    updated = Student(student_id=student_id, name=new_name, grades=new_grades)

    return [updated if s.id == student_id else s for s in students]


def update_student_grades(
    students: Sequence[Student],
    student_id: int,
    new_grades: Sequence[int],
) -> list[Student]:
    """Обновить список оценок студента по ID."""
    return update_student(students, student_id=student_id, grades=new_grades)


def sort_students(
    students: Sequence[Student],
    by: str = "avg",
    descending: bool | None = None,
) -> list[Student]:
    """Сортировать список студентов.

    Критерии:
        - 'avg': по убыванию среднего балла, затем по возрастанию ФИО (стабильность).
        - 'name': по алфавиту ФИО (a..z).
        - 'id': по возрастанию числового ID.

    Raises:
        ValidationError: Если указан неизвестный критерий сортировки.
    """
    by_norm = by.strip().lower()

    if by_norm == "avg":
        is_desc = True if descending is None else descending
        if is_desc:
            # Сортировка по убыванию average, затем по возрастанию имени и ID
            return sorted(
                students,
                key=lambda s: (-s.average, s.name.lower(), s.id),
            )
        return sorted(
            students,
            key=lambda s: (s.average, s.name.lower(), s.id),
        )

    if by_norm == "name":
        is_desc = False if descending is None else descending
        return sorted(
            students,
            key=lambda s: (s.name.lower(), s.id),
            reverse=is_desc,
        )

    if by_norm == "id":
        is_desc = False if descending is None else descending
        return sorted(
            students,
            key=lambda s: s.id,
            reverse=is_desc,
        )

    raise ValidationError(
        f"Недопустимый критерий сортировки '{by}'. Допустимые значения: 'avg', 'name', 'id'."
    )


def filter_students(
    students: Sequence[Student],
    min_avg: float | None = None,
    max_avg: float | None = None,
    name_query: str | None = None,
) -> list[Student]:
    """Фильтрация студентов по диапазону среднего балла и/или подстроке в ФИО."""
    result = list(students)
    if min_avg is not None:
        result = [s for s in result if s.average >= min_avg]
    if max_avg is not None:
        result = [s for s in result if s.average <= max_avg]
    if name_query is not None and name_query.strip():
        q = name_query.strip().lower()
        result = [s for s in result if q in s.name.lower()]
    return result


def calculate_stats(students: Sequence[Student]) -> dict[str, Any]:
    """Расчет базовой групповой статистики.

    Возвращает словарь:
        - count: количество студентов
        - overall_avg: средний балл по всем индивидуальным оценкам группы (или 0.0)
        - best_students: список студентов с наивысшим средним баллом
        - worst_students: список студентов с наименьшим средним баллом
    """
    count = len(students)
    if count == 0:
        return {
            "count": 0,
            "overall_avg": 0.0,
            "best_students": [],
            "worst_students": [],
        }

    all_grades: list[int] = [g for s in students for g in s.grades]
    overall_avg = round(sum(all_grades) / len(all_grades), 2) if all_grades else 0.0

    max_avg = max(s.average for s in students)
    min_avg = min(s.average for s in students)

    best_students = [s for s in students if s.average == max_avg]
    worst_students = [s for s in students if s.average == min_avg]

    return {
        "count": count,
        "overall_avg": overall_avg,
        "best_students": best_students,
        "worst_students": worst_students,
    }


def calculate_advanced_stats(students: Sequence[Student]) -> dict[str, Any]:
    """Расчет расширенной статистики (Бонус +3 балла):

    - базовая статистика
    - медиана средних баллов (median)
    - мода оценок группы (mode)
    - частотное распределение оценок по диапазонам (grade_distribution)
    """
    stats = calculate_stats(students)
    if stats["count"] == 0:
        stats.update({
            "median_avg": 0.0,
            "mode_grades": [],
            "grade_distribution": {
                "90-100 (Отлично)": 0,
                "75-89 (Хорошо)": 0,
                "60-74 (Удовлетворительно)": 0,
                "0-59 (Неудовлетворительно)": 0,
            },
        })
        return stats

    averages = [s.average for s in students]
    median_avg = round(float(statistics.median(averages)), 2)

    all_grades: list[int] = [g for s in students for g in s.grades]
    mode_grades: list[int] = []
    if all_grades:
        try:
            mode_grades = sorted(statistics.multimode(all_grades))
        except AttributeError:
            # Для старых версий fallback
            mode_grades = [statistics.mode(all_grades)]

    distribution = {
        "90-100 (Отлично)": sum(1 for g in all_grades if 90 <= g <= 100),
        "75-89 (Хорошо)": sum(1 for g in all_grades if 75 <= g < 90),
        "60-74 (Удовлетворительно)": sum(1 for g in all_grades if 60 <= g < 75),
        "0-59 (Неудовлетворительно)": sum(1 for g in all_grades if 0 <= g < 60),
    }

    stats.update({
        "median_avg": median_avg,
        "mode_grades": mode_grades,
        "grade_distribution": distribution,
    })
    return stats
