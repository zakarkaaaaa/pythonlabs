from __future__ import annotations

import argparse
import contextlib
import sys
from collections.abc import Sequence

from lab.errors import StudentAppError, ValidationError
from lab.io_utils import (
    export_to_json,
    export_to_markdown,
    export_top_n_to_csv,
    load_students_from_csv,
    save_students_to_csv,
)
from lab.models import Student
from lab.processing import (
    add_student,
    calculate_advanced_stats,
    remove_student,
    sort_students,
    update_student_grades,
)


def print_table(students: Sequence[Student], title: str = "Список студентов") -> None:
    """Выводит отформатированную таблицу."""
    print(f"\n=== {title} ===")
    if not students:
        print("Список пуст.")
        return

    header = f"{'ID':<6} | {'ФИО':<28} | {'Ср. балл':<9} | {'Оценки':<25}"
    sep = "-" * len(header)
    print(sep)
    print(header)
    print(sep)
    for s in students:
        grades_str = ", ".join(map(str, s.grades)) if s.grades else ""
        print(f"{s.id:<6} | {s.name:<28} | {s.average:<9.2f} | {grades_str:<25}")
    print(sep)
    print(f"Всего студентов: {len(students)}\n")


def display_stats(students: Sequence[Student]) -> None:
    """Вывести подробную базовую и расширенную статистику по группе."""
    stats = calculate_advanced_stats(students)
    print("\n" + "=" * 45)
    print("        СТАТИСТИКА ПО ГРУППЕ")
    print("=" * 45)
    print(f"Число студентов:              {stats['count']}")
    print(f"Общий средний балл (все оценки): {stats['overall_avg']:.2f}")

    if stats["count"] == 0:
        print("В группе пока нет данных для анализа.")
        print("=" * 45 + "\n")
        return

    best_names = ", ".join(f"{s.name} ({s.average:.2f})" for s in stats["best_students"])
    worst_names = ", ".join(f"{s.name} ({s.average:.2f})" for s in stats["worst_students"])
    print(f"Лучший(е) по среднему баллу:   {best_names}")
    print(f"Худший(е) по среднему баллу:    {worst_names}")

    # Расширенная статистика (бонус)
    print("\n--- Дополнительная статистика (Бонус) ---")
    print(f"Медиана средних баллов:        {stats['median_avg']:.2f}")
    modes_str = ", ".join(map(str, stats["mode_grades"])) if stats["mode_grades"] else "нет"
    print(f"Мода оценок:                   {modes_str}")
    print("Распределение оценок по категориям:")
    for category, count in stats["grade_distribution"].items():
        print(f"  • {category:<26}: {count}")
    print("=" * 45 + "\n")


def prompt_input(prompt: str, default: str | None = None) -> str:
    """Запросить пользовательский ввод со значением по умолчанию."""
    suffix = f" [{default}]" if default else ""
    try:
        user_val = input(f"{prompt}{suffix}: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return default or ""
    if not user_val and default is not None:
        return default
    return user_val


def parse_grades_input(raw: str) -> list[int]:
    """Преобразовать строку оценок через запятую или пробел в список чисел."""
    if not raw.strip():
        return []
    tokens = raw.replace(",", " ").split()
    grades: list[int] = []
    for token in tokens:
        try:
            val = int(token)
            if not (0 <= val <= 100):
                raise ValueError()
            grades.append(val)
        except ValueError as err:
            raise ValidationError(
                f"Некорректная оценка '{token}'. Оценки должны быть целыми числами от 0 до 100."
            ) from err
    return grades


def run_interactive_menu(initial_students: list[Student] | None = None) -> None:
    """Главный цикл интерактивного консольного меню."""
    students: list[Student] = list(initial_students or [])
    last_filepath = "data/students.csv"

    menu_text = """
==================================================
  Управление списком студентов и оценок (Лаб №2)
==================================================
1. Загрузка из CSV
2. Сохранение в CSV
3. Показ всех студентов
4. Добавление студента
5. Удаление по ID
6. Обновление оценок по ID
7. Показ статистики по группе
8. Экспорт ТОП-N студентов в CSV по среднему баллу
9. Сортировка (avg | name | id) и показ
10. Экспорт в другие форматы (JSON / Markdown) [Бонус]
0. Выход
--------------------------------------------------"""

    while True:
        print(menu_text)
        choice = prompt_input("Выберите пункт меню")

        if choice == "0":
            print("\nЗавершение работы программы.\n")
            break

        try:
            if choice == "1":
                path = prompt_input("Введите путь к CSV файлу", default=last_filepath)
                loaded = load_students_from_csv(path)
                students = loaded
                last_filepath = path
                print(f"[Успех] Загружено студентов: {len(students)} из файла '{path}'")

            elif choice == "2":
                if not students:
                    print("[Предупреждение] Текущий список студентов пуст, но файл будет создан.")
                path = prompt_input("Введите путь для сохранения CSV", default=last_filepath)
                save_students_to_csv(students, path, include_header=True)
                last_filepath = path
                print(f"[Успех] Данные успешно сохранены в '{path}' ({len(students)} записей).")

            elif choice == "3":
                print_table(students, title="Текущий список студентов")

            elif choice == "4":
                raw_id = prompt_input("Введите числовой ID студента")
                try:
                    student_id = int(raw_id)
                except ValueError:
                    print(f"[Ошибка ввода] ID должен быть целым числом, получено: '{raw_id}'")
                    continue

                name = prompt_input("Введите ФИО студента")
                raw_grades = prompt_input("Введите оценки через пробел или запятую (или оставьте пустым)")
                grades = parse_grades_input(raw_grades)

                new_student = Student(student_id=student_id, name=name, grades=grades)
                students = add_student(students, new_student)
                print(f"[Успех] Студент '{name}' (ID: {student_id}) успешно добавлен!")

            elif choice == "5":
                raw_id = prompt_input("Введите ID студента для удаления")
                try:
                    student_id = int(raw_id)
                except ValueError:
                    print(f"[Ошибка ввода] ID должен быть числом, получено: '{raw_id}'")
                    continue

                students = remove_student(students, student_id)
                print(f"[Успех] Студент с ID {student_id} успешно удален.")

            elif choice == "6":
                raw_id = prompt_input("Введите ID студента для обновления оценок")
                try:
                    student_id = int(raw_id)
                except ValueError:
                    print(f"[Ошибка ввода] ID должен быть числом, получено: '{raw_id}'")
                    continue

                raw_grades = prompt_input("Введите новый список оценок через пробел или запятую")
                grades = parse_grades_input(raw_grades)
                students = update_student_grades(students, student_id, grades)
                print(f"[Успех] Оценки для студента с ID {student_id} успешно обновлены.")

            elif choice == "7":
                display_stats(students)

            elif choice == "8":
                if not students:
                    print("[Информация] Список студентов пуст, экспорт невозможен.")
                    continue
                raw_n = prompt_input("Введите количество студентов (N) для ТОП-экспорта", default="5")
                try:
                    n = int(raw_n)
                    if n <= 0:
                        raise ValueError()
                except ValueError:
                    print(f"[Ошибка ввода] N должно быть положительным числом, получено: '{raw_n}'")
                    continue

                out_path = prompt_input("Введите путь для файла экспорта", default="data/top_students.csv")
                export_top_n_to_csv(students, out_path, n=n)
                print(f"[Успех] ТОП-{n} студентов экспортированы в '{out_path}'.")

            elif choice == "9":
                sort_key = prompt_input("Критерий сортировки (avg, name, id)", default="avg")
                sorted_list = sort_students(students, by=sort_key)
                print_table(sorted_list, title=f"Результат сортировки по '{sort_key}'")

            elif choice == "10":
                fmt = prompt_input("Выберите формат (json / md)", default="json").lower()
                if fmt == "json":
                    path = prompt_input("Путь для JSON файла", default="data/students.json")
                    export_to_json(students, path)
                    print(f"[Успех] Данные успешно экспортированы в JSON: '{path}'")
                elif fmt in ("md", "markdown"):
                    path = prompt_input("Путь для Markdown файла", default="data/students.md")
                    export_to_markdown(students, path)
                    print(f"[Успех] Таблица успешно экспортирована в Markdown: '{path}'")
                else:
                    print(f"[Ошибка] Неподдерживаемый формат: '{fmt}'. Допустимы: json, md.")

            else:
                print(f"[Ошибка] Неизвестный пункт меню: '{choice}'. Пожалуйста, выберите число от 0 до 10.")

        except StudentAppError as err:
            print(f"\n[Ошибка операции] {err}\n")
        except Exception as err:  # noqa: BLE001
            print(f"\n[Непредвиденная системная ошибка] {err}\n")


def parse_cli_args(args: Sequence[str] | None = None) -> argparse.Namespace:
    """Создание и парсинг аргументов командной строки"""
    parser = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--load",
        "-l",
        type=str,
        help="Путь к входному CSV файлу для автоматической загрузки",
    )
    parser.add_argument(
        "--save",
        "-s",
        type=str,
        help="Путь для сохранения итогового CSV файла",
    )
    parser.add_argument(
        "--top",
        type=int,
        help="Экспортировать ТОП-N студентов по среднему баллу в CSV",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Вывести статистику по группе и завершить работу",
    )
    parser.add_argument(
        "--sort",
        type=str,
        choices=["avg", "name", "id"],
        help="Отсортировать список студентов по указанному критерию",
    )
    parser.add_argument(
        "--format",
        "-f",
        choices=["csv", "json", "md"],
        default="csv",
        help="Формат вывода при сохранении (csv, json, md)",
    )
    return parser.parse_args(args)


def run_cli_batch(args: argparse.Namespace) -> int:
    """Выполнение команд в неинтерактивном пакетном режиме CLI."""
    students: list[Student] = []
    if args.load:
        try:
            students = load_students_from_csv(args.load)
            print(f"[CLI] Успешно загружено {len(students)} студентов из '{args.load}'")
        except StudentAppError as err:
            print(f"[CLI Ошибка загрузки] {err}", file=sys.stderr)
            return 1

    if args.sort:
        try:
            students = sort_students(students, by=args.sort)
            print(f"[CLI] Студенты отсортированы по '{args.sort}'")
        except StudentAppError as err:
            print(f"[CLI Ошибка сортировки] {err}", file=sys.stderr)
            return 1

    if args.stats:
        display_stats(students)

    if args.top is not None:
        out_path = args.save or "data/top_students.csv"
        try:
            export_top_n_to_csv(students, out_path, n=args.top)
            print(f"[CLI] ТОП-{args.top} студентов сохранены в '{out_path}'")
        except StudentAppError as err:
            print(f"[CLI Ошибка экспорта ТОП] {err}", file=sys.stderr)
            return 1

    if args.save and args.top is None:
        try:
            if args.format == "json":
                export_to_json(students, args.save)
            elif args.format == "md":
                export_to_markdown(students, args.save)
            else:
                save_students_to_csv(students, args.save)
            print(f"[CLI] Данные сохранены в '{args.save}' (формат: {args.format})")
        except StudentAppError as err:
            print(f"[CLI Ошибка сохранения] {err}", file=sys.stderr)
            return 1

    return 0


def _setup_console_encoding() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            with contextlib.suppress(AttributeError, OSError, ValueError):
                stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv: Sequence[str] | None = None) -> int:
    """Точка входа в программу."""
    _setup_console_encoding()
    args = parse_cli_args(argv)

    # аргументы
    if any([args.stats, args.top is not None, args.save, args.sort]) or (args.load and not sys.stdin.isatty()):
        return run_cli_batch(args)

    initial_students: list[Student] = []
    if args.load:
        try:
            initial_students = load_students_from_csv(args.load)
            print(f"Автоматически загружено {len(initial_students)} студентов из '{args.load}'.")
        except StudentAppError as err:
            print(f"Предупреждение: Не удалось загрузить '{args.load}': {err}")

    run_interactive_menu(initial_students)
    return 0


if __name__ == "__main__":
    sys.exit(main())
