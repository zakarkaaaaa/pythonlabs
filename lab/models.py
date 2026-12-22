"""Доменные модели для приложения управления студентами."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from lab.errors import ValidationError


class Student:
    """Представление студента с идентификатором, ФИО и списком оценок."""

    def __init__(
        self,
        student_id: int = 0,
        name: str = "",
        grades: Sequence[int] | None = None,
        *,
        id: int | None = None,
    ) -> None:
        """Инициализация студента с валидацией входных данных.

        Args:
            student_id: Уникальный числовой ID студента (> 0).
            name: ФИО студента (непустая строка).
            grades: Последовательность оценок от 0 до 100.
            id: Альтернативное имя аргумента для student_id.

        Raises:
            ValidationError: Если данные не соответствуют ограничениям.
        """
        resolved_id = id if id is not None else student_id

        if not isinstance(resolved_id, int) or isinstance(resolved_id, bool) or resolved_id <= 0:
            raise ValidationError(
                f"ID студента должен быть положительным целым числом (> 0), получено: {resolved_id!r}"
            )

        if not isinstance(name, str) or not name.strip():
            raise ValidationError(
                f"ФИО студента должно быть непустой строкой, получено: {name!r}"
            )

        clean_grades: list[int] = []
        if grades is not None:
            if not isinstance(grades, (list, tuple)):
                raise ValidationError(
                    f"Оценки должны быть списком или кортежем, получено: {type(grades).__name__}"
                )
            for g in grades:
                if not isinstance(g, int) or isinstance(g, bool) or not (0 <= g <= 100):
                    raise ValidationError(
                        f"Оценка должна быть целым числом в диапазоне [0..100], получено: {g!r}"
                    )
                clean_grades.append(int(g))

        self._id = resolved_id
        self._name = name.strip()
        self._grades = clean_grades

    @property
    def id(self) -> int:
        """Числовой идентификатор студента."""
        return self._id

    @property
    def name(self) -> str:
        """ФИО студента."""
        return self._name

    @property
    def grades(self) -> list[int]:
        """Копия списка оценок студента."""
        return list(self._grades)

    @property
    def average(self) -> float:
        """Средний балл по имеющимся оценкам. Для пустого списка возвращает 0.0."""
        if not self._grades:
            return 0.0
        return round(sum(self._grades) / len(self._grades), 2)

    def to_dict(self) -> dict[str, Any]:
        """Преобразование сущности в словарь."""
        return {
            "id": self._id,
            "name": self._name,
            "grades": list(self._grades),
            "average": self.average,
        }

    def __eq__(self, other: object) -> bool:
        """Сравнение двух студентов по значениям полей."""
        if not isinstance(other, Student):
            return NotImplemented
        return (
            self._id == other._id
            and self._name == other._name
            and self._grades == other._grades
        )

    def __hash__(self) -> int:
        """Хэш-функция студента по его ID."""
        return hash(self._id)

    def __repr__(self) -> str:
        """Строковое представление для отладки."""
        return f"Student(id={self._id}, name={self._name!r}, grades={self._grades})"

    def __str__(self) -> str:
        """Пользовательское строковое представление."""
        grades_str = ", ".join(map(str, self._grades)) if self._grades else "нет оценок"
        return f"ID: {self._id:3d} | {self._name:<25} | Ср. балл: {self.average:5.2f} | Оценки: [{grades_str}]"
