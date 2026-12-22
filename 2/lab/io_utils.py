"""Утилиты ввода-вывода для сохранения и экспорта данных студентов."""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lab.errors import CSVFormatError, FileOperationError
from lab.models import Student
from lab.processing import sort_students


def _is_header_row(row: Sequence[str]) -> bool:
    """Заголовочный ли ряд или нет"""
    if not row:
        return False
    first_cell = row[0].strip().lower()
    if first_cell in ("id", "ид", "код", "номер", "student_id", "№"):
        return True

    try:
        val = int(first_cell)
        return val <= 0
    except ValueError:
        return True


def load_students_from_csv(filepath: str | Path) -> list[Student]:
    """Загружает данные из csv файла
    
    Raises:
        FileOperationError: Если файл не найден или нет прав на чтение.
        CSVFormatError: Если формат CSV нарушен, или ошибка в парсинге полей.
    """
    path = Path(filepath)
    if not path.exists():
        raise FileOperationError(f"Файл '{filepath}' не найден.")
    if not path.is_file():
        raise FileOperationError(f"Указанный путь '{filepath}' не является файлом.")

    students: list[Student] = []
    seen_ids = set()

    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)
    except PermissionError as err:
        raise FileOperationError(f"Нет прав для чтения файла '{filepath}'.") from err
    except UnicodeDecodeError as err:
        raise FileOperationError(f"Файл '{filepath}' не удалось прочитать в кодировке UTF-8.") from err
    except OSError as err:
        raise FileOperationError(f"Ошибка при чтении файла '{filepath}': {err}") from err

    if not rows:
        return []

    start_index = 0
    if _is_header_row(rows[0]):
        start_index = 1

    for line_num, row in enumerate(rows[start_index:], start=start_index + 1):
        if not row or all(not cell.strip() for cell in row):
            continue

        if len(row) < 2:
            raise CSVFormatError(
                f"Строка {line_num}: недостаточно колонок (минимум id и name). Содержимое: {row}"
            )

        raw_id = row[0].strip()
        name = row[1].strip()

        try:
            student_id = int(raw_id)
            if student_id <= 0:
                raise ValueError()
        except ValueError as err:
            raise CSVFormatError(
                f"Строка {line_num}: некорректный ID '{raw_id}'."
            ) from err

        if not name:
            raise CSVFormatError(f"Строка {line_num}: ФИО студента не может быть пустым.")

        if student_id in seen_ids:
            raise CSVFormatError(
                f"Строка {line_num}: обнаружен повторяющийся ID студента {student_id}."
            )
        seen_ids.add(student_id)

        grades: list[int] = []
        for col_index, raw_grade in enumerate(row[2:], start=3):
            val_str = raw_grade.strip()
            if not val_str:
                # ячейка пустая - скип оценки
                continue
            try:
                grade_val = int(val_str)
                if not (0 <= grade_val <= 100):
                    raise ValueError()
            except ValueError as err:
                raise CSVFormatError(
                    f"Строка {line_num}, колонка {col_index}: некорректная оценка '{val_str}'. "
                    f"Ожидалось целое число в диапазоне [0;100]."
                ) from err
            grades.append(grade_val)

        students.append(Student(student_id=student_id, name=name, grades=grades))

    return students


def save_students_to_csv(
    students: Sequence[Student],
    filepath: str | Path,
    include_header: bool = True,
) -> None:
    """Сохраняет данные в csv

    Raises:
        FileOperationError: При ошибках записи в файл.
    """
    path = Path(filepath)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as err:
        raise FileOperationError(f"Не удалось создать директорию для файла '{filepath}': {err}") from err

    max_cnt_grades = max((len(s.grades) for s in students), default=0)

    try:
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            if include_header:
                header = ["id", "name", *(f"grade{i + 1}" for i in range(max_cnt_grades))]
                writer.writerow(header)

            for s in students:
                row = [str(s.id), s.name]
                for g in s.grades:
                    row.append(str(g))
                # Недостающие ячейки до max_cnt_grades
                padding = max_cnt_grades - len(s.grades)
                if padding > 0:
                    row.extend([""] * padding)
                writer.writerow(row)
    except PermissionError as err:
        raise FileOperationError(f"Нет прав для записи в файл '{filepath}'.") from err
    except OSError as err:
        raise FileOperationError(f"Ошибка при сохранении файла '{filepath}': {err}") from err


def export_top_n_to_csv(
    students: Sequence[Student],
    filepath: str | Path,
    n: int = 5,
) -> None:
    """Экспорт ТОП-N студентов по среднему баллу в csv.

    Колонки: id, name, average, grades.

    Raises:
        FileOperationError: При ошибках записи.
    """
    path = Path(filepath)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as err:
        raise FileOperationError(f"Не удалось создать директорию для файла '{filepath}': {err}") from err

    top_students = sort_students(students, by="avg")[:max(0,n)]

    try:
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "name", "average", "grades"])
            for s in top_students:
                grades_str = " ".join(map(str, s.grades))
                writer.writerow([str(s.id), s.name, f"{s.average:.2f}", grades_str])
    except PermissionError as err:
        raise FileOperationError(f"Нет прав для записи в файл '{filepath}'.") from err
    except OSError as err:
        raise FileOperationError(f"Ошибка при экспорте ТОП-N в файл '{filepath}': {err}") from err


def export_to_json(
    students: Sequence[Student],
    filepath: str | Path,
    indent: int = 2,
) -> None:
    """Экспорт списка студентов в JSON
    
    Raises:
        FileOperationError: При ошибках записи.
    """
    path = Path(filepath)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        data: list[dict[str, Any]] = [s.to_dict() for s in students]
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
    except PermissionError as err:
        raise FileOperationError(f"Нет прав для записи JSON в '{filepath}'.") from err
    except OSError as err:
        raise FileOperationError(f"Ошибка при экспорте в JSON '{filepath}': {err}") from err


def export_to_markdown(
    students: Sequence[Student],
    filepath: str | Path,
) -> None:
    """Экспорт списка студентов в таблицу MD
    
    Raises:
        FileOperationError: При ошибках записи.
    """
    path = Path(filepath)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# Список студентов",
            "| ID | ФИО | Средний балл | Оценки |",
            "|---|---|---|---|",
        ]
        for s in students:
            grades_str = ", ".join(map(str, s.grades)) if s.grades else ""
            lines.append(f"| {s.id} | {s.name} | {s.average:.2f} | {grades_str} |")
        lines.append("")

        with path.open("w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    except PermissionError as err:
        raise FileOperationError(f"Нет прав для записи Markdown в '{filepath}'.") from err
    except OSError as err:
        raise FileOperationError(f"Ошибка при экспорте в Markdown '{filepath}': {err}") from err
