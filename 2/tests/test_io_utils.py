"""Модульные тесты для файлового ввода-вывода, парсинга/сериализации CSV и экспорта в разные форматы."""

from __future__ import annotations

from pathlib import Path

import pytest

from lab.errors import CSVFormatError, FileOperationError
from lab.io_utils import (
    export_to_json,
    export_to_markdown,
    export_top_n_to_csv,
    load_students_from_csv,
    save_students_to_csv,
)
from lab.models import Student


def test_load_csv_with_header(valid_csv_header_path: Path) -> None:
    """Тест загрузки CSV-файла, содержащего строку заголовка."""
    students = load_students_from_csv(valid_csv_header_path)
    assert len(students) == 3
    assert students[0].id == 1
    assert students[0].name == "Иванов Иван"
    assert students[0].grades == [85, 90, 95]
    assert students[1].grades == [70, 80]
    assert students[2].grades == []


def test_load_csv_no_header(valid_csv_no_header_path: Path) -> None:
    """Тест загрузки CSV-файла без строки заголовка."""
    students = load_students_from_csv(valid_csv_no_header_path)
    assert len(students) == 3
    assert students[0].id == 1
    assert students[1].id == 2
    assert students[2].id == 3


def test_load_empty_csv(empty_csv_path: Path) -> None:
    """Тест того, что чтение пустого CSV-файла возвращает пустой список."""
    students = load_students_from_csv(empty_csv_path)
    assert students == []


def test_load_nonexistent_file(tmp_path: Path) -> None:
    """Тест того, что отсутствующий файл вызывает FileOperationError."""
    with pytest.raises(FileOperationError):
        load_students_from_csv(tmp_path / "does_not_exist.csv")


def test_load_corrupted_csv(corrupted_csv_path: Path) -> None:
    """Тест того, что CSV с нечисловым ID вызывает CSVFormatError."""
    with pytest.raises(CSVFormatError):
        load_students_from_csv(corrupted_csv_path)


def test_load_duplicate_id_csv(tmp_path: Path) -> None:
    """Тест того, что CSV с дублирующимся ID вызывает CSVFormatError."""
    file_path = tmp_path / "dup.csv"
    file_path.write_text("1,Иван,90\n1,Петр,80\n", encoding="utf-8")
    with pytest.raises(CSVFormatError):
        load_students_from_csv(file_path)


def test_load_invalid_grade_csv(tmp_path: Path) -> None:
    """Тест того, что CSV с оценкой вне диапазона вызывает CSVFormatError."""
    file_path = tmp_path / "bad_grade.csv"
    file_path.write_text("1,Иван,150\n", encoding="utf-8")
    with pytest.raises(CSVFormatError):
        load_students_from_csv(file_path)


def test_csv_roundtrip(tmp_path: Path, sample_students: list[Student]) -> None:
    """Тест того, что сохранение студентов в CSV и обратная загрузка сохраняют данные."""
    file_path = tmp_path / "roundtrip.csv"
    save_students_to_csv(sample_students, file_path, include_header=True)

    loaded_students = load_students_from_csv(file_path)
    assert len(loaded_students) == len(sample_students)
    for orig, loaded in zip(sample_students, loaded_students):
        assert orig.id == loaded.id
        assert orig.name == loaded.name
        assert orig.grades == loaded.grades
        assert orig.average == loaded.average


def test_csv_column_padding(tmp_path: Path) -> None:
    """Тест того, что сохранение CSV дополняет столбцы до максимального количества оценок."""
    students = [
        Student(1, "Студент А", [100, 90, 80]),
        Student(2, "Студент Б", [70]),
    ]
    file_path = tmp_path / "padded.csv"
    save_students_to_csv(students, file_path, include_header=True)

    lines = file_path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "id,name,grade1,grade2,grade3"
    assert lines[1] == "1,Студент А,100,90,80"
    assert lines[2] == "2,Студент Б,70,,"  # дополнено двумя запятыми


def test_export_top_n_to_csv(tmp_path: Path, sample_students: list[Student]) -> None:
    """Тест экспорта топ-N студентов (id, имя, средний балл, оценки в одной ячейке)."""
    file_path = tmp_path / "top_students.csv"
    export_top_n_to_csv(sample_students, file_path, n=3)

    content = file_path.read_text(encoding="utf-8").splitlines()
    assert content[0] == "id,name,average,grades"
    assert len(content) == 4  # Заголовок + 3 студента

    # Лучший студент — Алексеева Анна (100.0)
    assert content[1] == "4,Алексеева Анна,100.00,100"


def test_export_to_json(tmp_path: Path, sample_students: list[Student]) -> None:
    """Тест экспорта студентов в JSON."""
    file_path = tmp_path / "students.json"
    export_to_json(sample_students, file_path)

    import json
    data = json.loads(file_path.read_text(encoding="utf-8"))
    assert len(data) == len(sample_students)
    assert data[0]["id"] == sample_students[0].id
    assert data[0]["average"] == sample_students[0].average


def test_export_to_markdown(tmp_path: Path, sample_students: list[Student]) -> None:
    """Тест экспорта студентов в таблицу Markdown."""
    file_path = tmp_path / "students.md"
    export_to_markdown(sample_students, file_path)

    text = file_path.read_text(encoding="utf-8")
    assert "| ID | ФИО | Средний балл | Оценки |" in text
    assert "| 1 | Иванов Иван | 90.00 | 85, 90, 95 |" in text
