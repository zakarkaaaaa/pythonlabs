"""Тесты для взаимодействия с CLI, устойчивости к ошибкам и аргументов командной строки."""

from __future__ import annotations

from pathlib import Path

import pytest

from lab.main import main, parse_grades_input, run_interactive_menu
from lab.models import Student


def test_parse_grades_input_valid() -> None:
    """Тест парсинга строки оценок с запятыми и пробелами."""
    assert parse_grades_input("80, 90, 100") == [80, 90, 100]
    assert parse_grades_input("75 85 95") == [75, 85, 95]
    assert parse_grades_input("   ") == []


def test_cli_menu_exit(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Тест входа в меню и немедленного выхода."""
    inputs = iter(["0"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    run_interactive_menu([])
    captured = capsys.readouterr()
    assert "Завершение работы программы" in captured.out


def test_cli_menu_add_and_display(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Тест добавления студента через меню и отображения таблицы."""
    # 4: Добавить студента -> ID 10 -> "Тестов Тест" -> "80 90" -> 3: Показать -> 0: Выход
    inputs = iter([
        "4",
        "10",
        "Тестов Тест",
        "80 90",
        "3",
        "0",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    run_interactive_menu([])
    captured = capsys.readouterr()
    assert "Тестов Тест" in captured.out
    assert "85.00" in captured.out


def test_cli_menu_invalid_input_resilience(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Тест того, что неверный выбор в меню и некорректные данные не приводят к аварийному завершению CLI."""
    # Неверный пункт меню '999' -> Добавление студента с некорректным ID 'abc' -> Выход '0'
    inputs = iter([
        "999",
        "4",
        "abc",
        "0",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    run_interactive_menu([])
    captured = capsys.readouterr()
    assert "Неизвестный пункт меню" in captured.out
    assert "ID должен быть целым числом" in captured.out


def test_cli_batch_load_and_stats(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Тест пакетного режима CLI с аргументами --load и --stats."""
    file_path = tmp_path / "students.csv"
    file_path.write_text("1,Иванов,90\n2,Петров,80\n", encoding="utf-8")

    exit_code = main(["--load", str(file_path), "--stats"])
    assert exit_code == 0

    captured = capsys.readouterr()
    assert "Число студентов:              2" in captured.out
    assert "85.00" in captured.out


def test_cli_batch_top_export(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Тест пакетного режима CLI с аргументами --load, --top и --save."""
    in_file = tmp_path / "input.csv"
    in_file.write_text("1,Иван,90\n2,Петр,70\n3,Анна,100\n", encoding="utf-8")

    out_file = tmp_path / "top2.csv"
    exit_code = main(["--load", str(in_file), "--top", "2", "--save", str(out_file)])
    assert exit_code == 0

    assert out_file.exists()
    lines = out_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3  # Заголовок + 2 студента
    assert "Анна" in lines[1]
    assert "Иван" in lines[2]


def test_cli_menu_stats_and_sorting(
    sample_students: list[Student],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Тест пунктов меню 7 (статистика) и 9 (сортировка)."""
    # 7: Статистика -> 9: Сортировка по ср. баллу -> 0: Выход
    inputs = iter([
        "7",
        "9",
        "avg",
        "0",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    run_interactive_menu(sample_students)
    captured = capsys.readouterr()
    assert "СТАТИСТИКА ПО ГРУППЕ" in captured.out
    assert "Медиана средних баллов" in captured.out
    assert "Результат сортировки по 'avg'" in captured.out
