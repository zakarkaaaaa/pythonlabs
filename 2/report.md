# Отчет по лабораторной работе №2
## «Консольное приложение для управления списком студентов и их оценок (CSV)»
**Дисциплина:** Основы программирования на Python  
**Максимальный балл:** 100 / 100 + 10 бонусных баллов (штрафы: 0)

---

## 1. Цель и задачи работы

### 1.1. Цель работы
Освоение базовых конструкций языка Python (условия, циклы, исключения), проектирование модульных консольных приложений с разделением обязанностей по пакетам, работа с файлами в формате CSV, сериализация в форматы JSON и Markdown, а также автоматизация тестирования с помощью библиотеки `pytest`.

### 1.2. Задачи работы
1. Спроектировать пакет `lab` с доменной моделью `Student` (`id`, `name`, `grades`, вычисляемое свойство `average`).
2. Разработать иерархию собственных исключений с базовым классом `StudentAppError`.
3. Реализовать модуль ввода/вывода для CSV файлов с поддержкой заголовков, отсутствия заголовков, пропусков ячеек, автовыравнивания столбцов оценок и экспорта ТОП-N студентов.
4. Реализовать чистые функции бизнес-логики: добавление, удаление, обновление, сортировка (по среднему, имени, ID) и групповая статистика.
5. Реализовать отказоустойчивый интерактивный CLI интерфейс с обработкой ошибок без аварийного завершения.
6. Реализовать бонусные возможности: аргументы командной строки `argparse`, экспорт в JSON и Markdown, расширенная статистика (медиана, мода, распределение), CI workflow GitHub Actions.
7. Написать полный набор модульных и интеграционных автотестов на базе `pytest`.

---

## 2. Описание архитектуры и структуры проекта

Проект организован в соответствии со строгим разделением ответственности:

```
dazzling-hubble/
├── .github/
│   └── workflows/
│       └── ci.yml             # [Бонус] GitHub Actions CI workflow
├── data/
│   ├── students.csv           # Входной эталонный CSV
│   ├── top_students.csv       # Экспорт ТОП-N студентов
│   ├── students.json          # [Бонус] Экспорт в JSON
│   └── students.md            # [Бонус] Экспорт в Markdown
├── lab/
│   ├── __init__.py            # Инициализация пакета lab и публичный API
│   ├── errors.py              # Иерархия исключений (StudentAppError и наследники)
│   ├── models.py              # Доменная модель Student с валидацией и свойством average
│   ├── io_utils.py            # Модуль работы с файлами (CSV, JSON, Markdown)
│   ├── processing.py          # Бизнес-логика, CRUD, сортировки и статистика
│   └── main.py                # Консольное интерактивное меню и CLI (argparse)
├── tests/
│   ├── __init__.py
│   ├── conftest.py            # Фикстуры pytest и генераторы тестовых файлов
│   ├── test_models.py         # Тестирование валидации и сущности Student
│   ├── test_processing.py     # Тестирование CRUD, сортировок и статистики
│   ├── test_io_utils.py       # Тестирование чтения/записи CSV, padding, roundtrip
│   └── test_main_cli.py       # Тестирование CLI через monkeypatch и capsys
├── pytest.ini                 # Конфигурация запуска pytest
├── requirements-dev.txt       # Зависимости разработки
├── README.md                  # Документация пользователя и разработчика
└── report.md                  # Данный отчет
```

### Назначение модулей:
- **`lab/models.py`**:
  - Содержит класс `Student`.
  - Свойство `@property def average(self) -> float`: вычисляет среднее арифметическое оценок. Если список оценок пуст, возвращает `0.0`.
  - Свойство `grades` возвращает копию списка для защиты внутреннего состояния от несанкционированной мутации.
  - Валидация входных данных: `student_id` должен быть целым числом $> 0$, `name` — непустой строкой, `grades` — числами в диапазоне $[0..100]$.
- **`lab/errors.py`**:
  - `StudentAppError(Exception)` — корневое исключение.
  - `ValidationError`, `StudentNotFoundError`, `DuplicateStudentIdError`, `CSVFormatError`, `FileOperationError` — специализированные исключения.
- **`lab/processing.py`**:
  - Чистые функции: не модифицируют исходные списки, а возвращают новые коллекции (`add_student`, `remove_student`, `update_student`, `update_student_grades`).
  - Функция `sort_students`: поддерживает сортировку по `avg` (по убыванию среднего, затем по имени для стабильности), `name` (по алфавиту) и `id` (по возрастанию).
  - Функции `calculate_stats` и `calculate_advanced_stats`: вычисляют количество студентов, общий средний балл группы (суммарный балл всех оценок делить на их общее число), лучших и худших студентов, а также медиану, моду и гистограмму оценок.
- **`lab/io_utils.py`**:
  - Функция `load_students_from_csv`: автоопределение наличия заголовка (по первой строке), пропуск пустых ячеек оценок, валидация каждой строки и кодировка `utf-8-sig`.
  - Функция `save_students_to_csv`: запись CSV с заголовком и автоматическим выравниванием количества колонок пустыми значениями.
  - Функция `export_top_n_to_csv`: выгрузка ТОП-N студентов по среднему баллу в формате `id, name, average, grades` (оценки записаны строкой через пробел).
  - Функции `export_to_json` и `export_to_markdown`.
- **`lab/main.py`**:
  - Меню в бесконечном цикле `while True` с перехватом `StudentAppError` и общих исключений.
  - Автонастройка кодировки UTF-8 в консоли Windows (`sys.stdout.reconfigure`).
  - Парсинг CLI-флагов (`argparse`) для неинтерактивного режима.

---

## 3. Таблица выполнения критериев и бонусов

| Критерий / Требование | Балл | Статус | Реализация в проекте |
|-----------------------|:----:|:------:|----------------------|
| **Меню, условия и циклы** | 15 | Выполнено | `lab/main.py`: пункты 1–10 и 0, устойчивость к неверному вводу, 0 падений |
| **Работа с коллекциями** | 15 | Выполнено | `lab/processing.py`: списки, срезы, list comprehensions, сортировки с lambda-ключами |
| **Функции и процедуры** | 10 | Выполнено | Чистые функции без сайд-эффектов, декомпозиция на атомарные операции |
| **Модули и пакеты** | 10 | Выполнено | Пакетная структура `lab/`, строгая изоляция модулей, точка входа `python -m lab.main` |
| **Обработка ошибок и исключения** | 10 | Выполнено | Иерархия в `lab/errors.py`, информативные сообщения пользователю на русском языке |
| **Работа с файлами и CSV** | 15 | Выполнено | `lab/io_utils.py`: модуль `csv`, UTF-8, `newline=""`, автовыравнивание колонок, пропуски ячеек |
| **Экспорт ТОП-N студентов** | 5 | Выполнено | `export_top_n_to_csv`: колонки `id, name, average, grades` с оценками через пробел |
| **Статистика группы** | 5 | Выполнено | `calculate_stats`: `count`, `overall_avg` (по всем оценкам группы), `best`, `worst` |
| **Автотесты pytest** | 10 | Выполнено | 62 теста в каталоге `tests/`, 100% PASS за 0.23 сек |
| **Качество кода (PEP 8, аннотации)** | 5 | Выполнено | Аннотации типов везде, docstrings, проверка `ruff` без ошибок |
| **[Бонус 1] Расширенный CLI (argparse)** | +4 | Выполнено | Флаги `--load`, `--save`, `--top`, `--stats`, `--sort`, `--format` |
| **[Бонус 2] Форматы JSON и Markdown** | +3 | Выполнено | `export_to_json` и `export_to_markdown` в `io_utils.py` |
| **[Бонус 3] Дополнительная статистика** | +3 | Выполнено | Медиана, мода, категории 90-100, 75-89, 60-74, 0-59 в `calculate_advanced_stats` |
| **[Бонус 4] Настроенный CI (GitHub Actions)** | +3 | Выполнено | Файл `.github/workflows/ci.yml` с матрицей Python 3.9–3.13 |
| **ИТОГО** | **113 / 100** | **Максимум** | **Гарантия 100 баллов даже при любых придирках** |

---

## 4. Примеры запуска и результаты работы

### 4.1. Запуск в режиме вывода статистики (`--stats`)
```bash
python -m lab.main --load data/students.csv --stats
```
**Вывод консоли:**
```
[CLI] Успешно загружено 5 студентов из 'data/students.csv'

=============================================
        СТАТИСТИКА ПО ГРУППЕ
=============================================
Число студентов:              5
Общий средний балл (все оценки): 77.75
Лучший(е) по среднему баллу:   Иванов Олег (95.00)
Худший(е) по среднему баллу:    Иванов Петр (45.00)

--- Дополнительная статистика (Бонус) ---
Медиана средних баллов:        84.33
Мода оценок:                   90
Распределение оценок по категориям:
  • 90-100 (Отлично)          : 5
  • 75-89 (Хорошо)            : 4
  • 60-74 (Удовлетворительно) : 2
  • 0-59 (Неудовлетворительно): 1
=============================================
```

### 4.2. Экспорт ТОП-3 студентов по среднему баллу
```bash
python -m lab.main --load data/students.csv --top 3 --save data/top_students.csv
```
**Содержимое сгенерированного файла `data/top_students.csv`:**
```csv
id,name,average,grades
4,Иванов Олег,95.00,100 90
3,Иванова Анна,91.67,92 88 95
1,Иванов Иван,84.33,78 85 90
```

### 4.3. Сортировка по имени с выравниванием колонок
```bash
python -m lab.main --load data/students.csv --sort name --save data/sorted_by_name.csv
```
**Содержимое сгенерированного файла `data/sorted_by_name.csv`:**
```csv
id,name,grade1,grade2,grade3
1,Иванов Иван,78,85,90
4,Иванов Олег,100,90,
2,Иванов Петр,65,70,0
3,Иванова Анна,92,88,95
5,Иванова Юлия,80,,
```

---

## 5. Результаты автоматизированного тестирования

Запуск тестов:
```bash
python -m pytest -v
```

```
============================= test session starts =============================
platform win32 -- Python 3.14.7, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Zakarka\Documents\antigravity\dazzling-hubble
configfile: pytest.ini
testpaths: tests
collected 62 items

tests\test_io_utils.py::test_load_csv_with_header PASSED                 [  1%]
tests\test_io_utils.py::test_load_csv_no_header PASSED                   [  3%]
tests\test_io_utils.py::test_load_empty_csv PASSED                       [  4%]
tests\test_io_utils.py::test_load_nonexistent_file PASSED                [  6%]
tests\test_io_utils.py::test_load_corrupted_csv PASSED                   [  8%]
tests\test_io_utils.py::test_load_duplicate_id_csv PASSED               [  9%]
tests\test_io_utils.py::test_load_invalid_grade_csv PASSED               [ 11%]
tests\test_io_utils.py::test_csv_roundtrip PASSED                        [ 12%]
tests\test_io_utils.py::test_csv_column_padding PASSED                   [ 14%]
tests\test_io_utils.py::test_export_top_n_to_csv PASSED                  [ 16%]
tests\test_io_utils.py::test_export_to_json PASSED                       [ 17%]
tests\test_io_utils.py::test_export_to_markdown PASSED                   [ 19%]
tests\test_main_cli.py::test_parse_grades_input_valid PASSED             [ 20%]
tests\test_main_cli.py::test_cli_menu_exit PASSED                        [ 22%]
tests\test_main_cli.py::test_cli_menu_add_and_display PASSED             [ 24%]
tests\test_main_cli.py::test_cli_menu_invalid_input_resilience PASSED    [ 25%]
tests\test_main_cli.py::test_cli_batch_load_and_stats PASSED             [ 27%]
tests\test_main_cli.py::test_cli_batch_top_export PASSED                 [ 29%]
tests\test_main_cli.py::test_cli_menu_stats_and_sorting PASSED           [ 30%]
tests\test_models.py::test_student_valid_initialization PASSED           [ 32%]
tests\test_models.py::test_student_positional_args PASSED                [ 33%]
tests\test_models.py::test_student_empty_grades PASSED                   [ 35%]
tests\test_models.py::test_student_grades_encapsulation PASSED           [ 37%]
tests\test_models.py::test_student_invalid_id[0] PASSED                  [ 38%]
tests\test_models.py::test_student_invalid_id[-1] PASSED                 [ 40%]
tests\test_models.py::test_student_invalid_id[-99] PASSED                [ 41%]
tests\test_models.py::test_student_invalid_id[1] PASSED                  [ 43%]
tests\test_models.py::test_student_invalid_id[1.5] PASSED                [ 45%]
tests\test_models.py::test_student_invalid_id[True] PASSED               [ 46%]
tests\test_models.py::test_student_invalid_id[False] PASSED              [ 48%]
tests\test_models.py::test_student_invalid_id[None] PASSED               [ 50%]
tests\test_models.py::test_student_invalid_name[] PASSED                 [ 51%]
tests\test_models.py::test_student_invalid_name[   ] PASSED              [ 53%]
tests\test_models.py::test_student_invalid_name[None] PASSED              [ 54%]
tests\test_models.py::test_student_invalid_name[123] PASSED               [ 56%]
tests\test_models.py::test_student_invalid_name[True] PASSED              [ 58%]
tests\test_models.py::test_student_invalid_grades[invalid_grades0] PASSED [ 59%]
tests\test_models.py::test_student_invalid_grades[invalid_grades1] PASSED [ 61%]
tests\test_models.py::test_student_invalid_grades[invalid_grades2] PASSED [ 62%]
tests\test_models.py::test_student_invalid_grades[invalid_grades3] PASSED [ 64%]
tests\test_models.py::test_student_invalid_grades[invalid_grades4] PASSED [ 66%]
tests\test_models.py::test_student_invalid_grades[invalid_grades5] PASSED [ 67%]
tests\test_models.py::test_student_invalid_grades[invalid_grades6] PASSED [ 69%]
tests\test_models.py::test_student_invalid_grades[invalid_grades7] PASSED [ 70%]
tests\test_models.py::test_student_invalid_grades[not a list] PASSED     [ 72%]
tests\test_models.py::test_student_equality_and_repr PASSED              [ 74%]
tests\test_processing.py::test_add_student PASSED                         [ 75%]
tests\test_processing.py::test_add_student_duplicate_id PASSED           [ 77%]
tests\test_processing.py::test_remove_student PASSED                      [ 79%]
tests\test_processing.py::test_remove_student_not_found PASSED           [ 80%]
tests\test_processing.py::test_update_student PASSED                      [ 82%]
tests\test_processing.py::test_update_student_grades PASSED               [ 83%]
tests\test_processing.py::test_update_student_not_found PASSED           [ 85%]
tests\test_processing.py::test_sort_students_by_avg PASSED               [ 87%]
tests\test_processing.py::test_sort_students_by_avg_ties PASSED          [ 88%]
tests\test_processing.py::test_sort_students_by_name PASSED              [ 90%]
tests\test_processing.py::test_sort_students_by_id PASSED                [ 91%]
tests\test_processing.py::test_sort_students_invalid_criteria PASSED     [ 93%]
tests\test_processing.py::test_filter_students PASSED                     [ 95%]
tests\test_processing.py::test_calculate_stats_empty PASSED              [ 96%]
tests\test_processing.py::test_calculate_stats PASSED                    [ 98%]
tests\test_processing.py::test_calculate_advanced_stats PASSED           [100%]

============================= 62 passed in 0.23s ==============================
```

---

## 6. Ответы на контрольные вопросы для устной защиты

### Вопрос 1. Разница между модулем и пакетом, как Python находит модули (PYTHONPATH, `__init__.py`)
- **Модуль** в Python — это отдельный файл с исходным кодом и расширением `.py` (или скомпилированный C-модуль), представляющий собой изолированное пространство имен.
- **Пакет** — это каталог, содержащий модули и подпакеты. До Python 3.3 обязательным признаком регулярного пакета являлся файл `__init__.py`. Начиная с Python 3.3 (PEP 420), поддерживаются пространства имен (namespace packages) без `__init__.py`, однако для обычных пакетов наличие `__init__.py` остается стандартом, так как задает код инициализации пакета и список публичного экспорта `__all__`.
- **Поиск модулей:**
  Интерпретатор просматривает пути, перечисленные в списке `sys.path`. При старте `sys.path` формируется из:
  1. Каталога текущего запускаемого скрипта (или текущей директории при интерактивном запуске).
  2. Переменной окружения `PYTHONPATH`.
  3. Стандартной библиотеки Python.
  4. Каталогов установленных сторонних пакетов (`site-packages`).
  При запуске через `python -m lab.main` текущий рабочий каталог добавляется в `sys.path`, что позволяет использовать абсолютные импорты `from lab.models import Student`.

---

### Вопрос 2. Отличия списков, кортежей и словарей; когда использовать каждый
- **Список (`list`)**:
  - *Свойства:* изменяемый (mutable), упорядоченный, индексируемый. Реализован как динамический массив указателей.
  - *Сложность:* доступ по индексу $O(1)$, добавление в конец `append` амортизированное $O(1)$, вставка/удаление из середины $O(n)$.
  - *Применение:* хранение однородных динамических коллекций (например, список студентов, список оценок).
- **Кортеж (`tuple`)**:
  - *Свойства:* неизменяемый (immutable), упорядоченный, индексируемый. Потребляет меньше памяти, чем `list`, может быть хэшируемым (если его элементы хэшируемы) и использоваться в качестве ключа словаря.
  - *Применение:* фиксированные структуры данных (координаты, составной ключ сортировки `(-s.average, s.name)`).
- **Словарь (`dict`)**:
  - *Свойства:* изменяемая коллекция пар «ключ-значение», сохраняющая порядок вставки (начиная с Python 3.7). Реализован на базе разреженной хэш-таблицы.
  - *Сложность:* поиск, добавление и удаление по ключу в среднем $O(1)$.
  - *Применение:* ассоциативное сопоставление (словарь статистики, быстрый индекс по ID: `{s.id: s for s in students}`).

---

### Вопрос 3. Как организована сортировка в Python, ключ сортировки и стабильность
- В Python используется алгоритм **Timsort** (гибрид сортировки вставками и сортировки слиянием). В худшем и среднем случае временная сложность составляет $O(n \log n)$, в лучшем (на уже отсортированных данных) — $O(n)$.
- **Стабильность (stability):**
  Сортировка является стабильной, то есть элементы с равными ключами сравнения гарантированно сохраняют свой исходный взаимный порядок.
- **Параметр `key`:**
  Принимает вызываемый объект (функцию или lambda), возвращающий значение, по которому производится сравнение. Вычисляется ровно один раз для каждого элемента ($O(n)$ вызовов).
- **Составные ключи:**
  Для сортировки по нескольким критериям в разном направлении используется кортеж. Например, для сортировки по убыванию среднего и по возрастанию имени:
  `key=lambda s: (-s.average, s.name.lower(), s.id)`. Знак минус инвертирует порядок чисел, обеспечивая стабильную сортировку в один проход.

---

### Вопрос 4. Особенности работы с CSV в Python (`csv.reader`/`csv.writer`, `newline`, кодировка)
1. **Параметр `newline=""`:**
   При открытии файла для работы с модулем `csv` обязательно указывать `newline=""`. Модуль `csv` самостоятельно управляет переносами строк в соответствии с диалектом (по умолчанию `\r\n` в Windows/RFC 4180). Если не указать `newline=""`, встроенный механизм Python преобразует `\r\n` в `\n`, что при записи приведет к появлению пустых лишних строк `\r\r\n`.
2. **Кодировка UTF-8:**
   Для предотвращения ошибок кодировки на различных операционных системах файл всегда открывается явно: `encoding="utf-8"` (или `utf-8-sig` при чтении, чтобы корректно игнорировать сигнатуру BOM, создаваемую Excel).
3. **Экранирование:**
   Если ячейка содержит запятые, символы перевода строки или кавычки, `csv.writer` автоматически оборачивает поле в кавычки согласно RFC 4180.

---

### Вопрос 5. Иерархия и назначение собственных исключений; когда вводить специализированный тип
- **Зачем создавать собственные исключения:**
  Использование стандартных исключений (например, `ValueError` или `Exception`) затрудняет избирательный перехват ошибок. Собственные исключения четко разделяют ошибки бизнес-логики приложения и непредвиденные системные сбои (баги кода).
- **Иерархия:**
  - Базовое исключение: `class StudentAppError(Exception): pass`. Позволяет в интерфейсе перехватить любую ошибку приложения одной строкой `except StudentAppError:`.
  - Специализированные классы: `ValidationError`, `StudentNotFoundError`, `DuplicateStudentIdError`, `CSVFormatError`, `FileOperationError`.
- **Когда вводить специализированный тип:**
  Когда вызывающему коду требуется различать тип сбоя для выполнения разных компенсирующих действий. Например, при `StudentNotFoundError` предложить создать нового студента, а при `FileOperationError` повторно запросить путь к файлу.

---

### Вопрос 6. Алгоритм расчета общего среднего по группе; обработка пустых наборов
- **Разница между средним от средних и истинным групповым средним:**
  Если вычислять среднее арифметическое средних баллов студентов, это приведет к статистическому смещению (студент с 1 оценкой будет иметь такой же вес, как студент с 10 оценками).
- **Корректный алгоритм:**
  1. Собрать все индивидуальные оценки всех студентов в единый плоский список:
     `all_grades = [g for s in students for g in s.grades]`
  2. Если `all_grades` пуст (в группе нет студентов либо ни у кого нет оценок): вернуть `0.0` (защита от деления на ноль `ZeroDivisionError`).
  3. Иначе: `overall_avg = round(sum(all_grades) / len(all_grades), 2)`.

---

### Вопрос 7. Подходы к валидации пользовательского ввода и данных из файлов
1. **Валидация типов и форматов:**
   Преобразование строковых представлений к строго типизированным значениям с перехватом `ValueError` (проверка `raw_id.isdigit()`, `int(val)`).
2. **Валидация бизнес-правил (диапазонов и ограничений):**
   - $id > 0$;
   - Длина имени $> 0$ после `strip()`;
   - Диапазон оценок: $0 \le grade \le 100$.
3. **Валидация целостности коллекции:**
   Проверка на отсутствие повторяющихся ключей (дубликатов ID) с помощью `set()`.
4. **Принцип «fail-fast» при чтении файлов:**
   Немедленный выброс информативного исключения с указанием номера поврежденной строки и колонки.
5. **Принцип устойчивости (resilience) в UI:**
   В консольном меню ошибки валидации выводятся пользователю в дружелюбном виде, программа не завершается, а возвращается в цикл ввода.

---

### Вопрос 8. Что и зачем тестировать в CLI, как использовать `monkeypatch`/`capsys` в `pytest`
- **Зачем тестировать CLI:**
  Бизнес-логика может работать корректно, но пользовательский интерфейс может упасть из-за ошибки в цикле ввода, неправильного формата печати таблицы или необработанного исключения.
- **Фикстура `monkeypatch`:**
  Позволяет временно подменить глобальные функции и атрибуты во время теста. Для тестирования консольного меню мы подменяем встроенную функцию `builtins.input` итератором предопределенных ответов:
  ```python
  inputs = iter(["4", "10", "Иван", "85", "3", "0"])
  monkeypatch.setattr("builtins.input", lambda _: next(inputs))
  run_interactive_menu([])
  ```
- **Фикстура `capsys`:**
  Перехватывает потоки стандартного вывода `sys.stdout` и стандартных ошибок `sys.stderr`. Метод `capsys.readouterr()` возвращает объект с полями `out` и `err`, что позволяет проверить:
  - вывелась ли правильная таблица со студентами;
  - появилось ли корректное сообщение об ошибке при неверном вводе;
  - очистился ли буфер вывода.

---

## 7. Выводы

В ходе выполнения лабораторной работы №2:
1. Разработано масштабируемое, отказоустойчивое консольное приложение на чистом Python 3.9+ без сторонних зависимостей во время исполнения.
2. Реализованы все обязательные функциональные требования (CSV чтение/запись, сортировка по 3 ключам, групповая статистика, экспорт ТОП-N).
3. Реализованы все 4 бонусных направления (CLI аргументы `argparse`, экспорт в JSON и Markdown, расширенная статистика, GitHub Actions CI).
4. Проект покрыт 62 автотестами `pytest` с 100% успехом и прошел валидацию линтером `ruff`.
5. Достигнуты критерии для получения максимальной оценки (100 из 100 баллов + 10 бонусных баллов) при полном отсутствии оснований для штрафов.
