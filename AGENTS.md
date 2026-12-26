# AGENTS.md

## Обзор проекта

`calculate_days_from_date` — консольная утилита на Python для расчёта дат платежей и количества
дней до/после даты. Поддерживаются два вида событий:
- `INTERVAL` (`kind: "interval"`) — `start_date + num_days`; показывает дату платежа, сколько
  дней прошло с даты старта и сколько дней осталось до/прошло после даты платежа; `num_days`
  может быть отрицательным;
- `TARGET` (`kind: "target"`) — явная целевая дата (`target_date`) без даты старта и числа дней;
  показывает, сколько дней осталось до даты или прошло после неё.

Оба вида событий в JSON могут быть повторяющимися (необязательные поля `repeat`:
`daily`/`weekly`/`monthly`/`quarterly`/`yearly`, `repeat_interval` — положительное целое, по умолчанию 1,
`repeat_until` — последняя допустимая дата включительно). Без `repeat` событие одноразовое, а
`repeat_interval`/`repeat_until` без `repeat` запрещены. Якорь — дата платежа/целевая дата
(`interval`: `start_date + num_days`); итерации считаются от исходного якоря (31.01 → 28.02 → 31.03,
29.02 в високосные годы сохраняется), для `interval` дата старта итерации = дата платежа − `num_days`.
В отчёте показывается ближайшая дата сегодня/в будущем (или последняя допустимая прошедшая, если
`repeat_until` уже прошёл) и строка `Repeats: ...`. Legacy `.py` и ручной ввод повторений не
поддерживают (только JSON).

Если событий в отчёте больше одного, заголовок каждого блока в консоли и файле содержит номер
`[N/M] title` (например `################################# [1/2] phone #################################`);
номер жёлтый только в консоли, в файл ANSI-цвета не пишутся. Для одиночного события номер не выводится.
Все блоки одного отчёта имеют общую ширину: базовая — 80 символов, при длинном заголовке
расширяется по самому длинному `[N/M] title` (не менее 3 `#` с каждой стороны). Заголовки событий
обрезаются по краям (`strip`).

Программа печатает отформатированный отчёт в консоль и сохраняет его в текстовый файл в
`<base_dir>/YYYY-MM-DD/output_YYYY-MM-DD[_N].txt`. По умолчанию `<base_dir>` —
`<app_dir>/Dates_from_history`, где `<app_dir>` — папка exe (для собранного бинарника) или
корень проекта; `--history-dir PATH` заменяет `Dates_from_history` (отчёты пишутся в
`<history-dir>/YYYY-MM-DD/...`).

CLI-аргументы (`calcdays/cli.py`): `--config PATH` (`.json` или legacy `.py`), `--history-dir PATH`,
`--ics PATH` (экспорт ближайших событий в iCalendar-файл без интерактивного вопроса), `--remind-days DAYS`
(дни напоминаний через запятую для `.ics`, по умолчанию `5,0`), `--help`.

После отчёта программа спрашивает `Export upcoming events to .ics calendar? (Y/N)` (пусто = `N`); при `Y`
просит путь (пусто = `<app_dir>/ics/calendar.ics`, относительные пути в т.ч. голое имя файла разрешаются
внутри `<app_dir>/ics`, абсолютные — как введены; `Q` = отмена; путь без расширения получает `.ics`,
иное расширение отклоняется с переспросом; если файл уже существует — вопрос `O`/`Q` на перезапись/отмену).
При явном `--ics PATH` вопросы пропускаются, существующий файл перезаписывается сразу. Сохранение `.ics`
(UTF-8, CRLF, RFC 5545): все события — all-day `VEVENT`; повторяющиеся получают `RRULE` (для якоря 31-го
числа в monthly/quarterly добавляется `BYMONTHDAY=-1`, для 29 февраля в yearly — `BYMONTH=2;BYMONTHDAY=-1`,
чтобы совпадать с clamping отчёта); на каждое событие — `VALARM` для каждого дня из `--remind-days`
(`TRIGGER:-P5D`, `TRIGGER:PT0S`); UID детерминированный; события с `days_until < 0` (прошедшие одиночные и
завершившиеся серии) пропускаются; родительские папки создаются, запись атомарная; в консоль печатается
`ICS calendar saved: <path>` (или `ICS calendar overwritten: <path>` при замене существующего), в лог — путь либо `skipped`/`cancelled`.

Каждый запуск пишет UTF-8 лог в `<app_dir>/logs/calc_days_YYYY-MM-DD.log` (дата — дата расчёта/отчёта);
уровень по умолчанию `INFO`, переопределяется переменной окружения `CALCDAYS_LOG_LEVEL`.

Режимы ввода (выбор в главном меню):
- `M` — ручной ввод (данные не сохраняются в исходники автоматически, только в отчёт; после ввода
  можно по запросу сохранить события в JSON-конфиг); после выбора режима спрашивается тип события:
  `I` (интервал) или `T` (целевая дата);
- `F` — чтение событий из JSON (`date_calculation.json` или путь из `--config`) либо legacy
  Python-конфига (`date_calculation.py`); примеры — `date_calculation_example.json` и
  `date_calculation_example.py`;
- `Q` — выход.

## Стек и зависимости

- Python 3.13 (виртуальное окружение `.venv/`), минимально требуется Python 3.11 (`logging.getLevelNamesMapping`).
- Python-пакет `calcdays` (устанавливается через `pyproject.toml`), команда `calcdays`, запуск `python -m calcdays`; корневой `main.py` — тонкая обёртка для совместимости.
- Runtime: `colorama==0.4.6` (цветной вывод, `init(autoreset=True)` в `calcdays/main.py`); `requirements.txt`.
- Сборка: `pyinstaller==6.15.0` (+ `altgraph`, `packaging`, `pefile`, `pyinstaller-hooks-contrib`, `setuptools`; `pywin32-ctypes` только для Windows) — `requirements-build.txt`.
- Тесты: стандартный `unittest` + `unittest.mock` (pytest не используется). CI — GitHub Actions (`.github/workflows/tests.yml`) на `ubuntu-latest`, `windows-latest` и `macos-latest` с Python 3.13.
- Релизы: `.github/workflows/release.yml` по тегу `v*` (тег обязан совпадать с `v{__version__}`): тесты, PyInstaller-сборка на Windows/Linux/macOS, smoke-тест `--help`, архивы через `scripts/package_release.py`, wheel/sdist через `python -m build`, `SHA256SUMS.txt` и GitHub Release через `gh`. Публикация на PyPI отложена (Trusted Publishing позже).
- `requirements.txt` и `requirements-build.txt` — UTF-8; проект кроссплатформенный (Windows/Linux/macOS), Windows-специфичных API в коде нет. `calcdays.spec` собирает `dist/calcdays.exe` на Windows и `dist/calcdays` на Linux/macOS (PyInstaller не умеет кросс-компиляцию).

## Структура

| Файл | Назначение |
| --- | --- |
| `main.py` | Тонкая обёртка для запуска из checkout (`from calcdays.cli import run`), совместимость с прежним `python main.py`. |
| `pyproject.toml` | Упаковка setuptools: пакет `calcdays`, динамическая версия из `calcdays.__version__`, зависимость `colorama==0.4.6`, `requires-python >= 3.11`, console script `calcdays = calcdays.cli:run`, метаданные MIT/README/URLs. |
| `calcdays/__init__.py` | Версия пакета `__version__` (сейчас `0.1.0`, SemVer; тег релиза `vX.Y.Z` должен совпадать). |
| `calcdays/__main__.py` | Точка входа `python -m calcdays` → `cli.run()`. |
| `calcdays/main.py` | Тонкий CLI: `select_mode`, `collect_events`, `maybe_save_manual_config`, `render_and_save` (возвращает `results`), `maybe_export_ics` (интерактивный экспорт после отчёта или явный `ics_path`), `main(today=None, config_path=None, history_dir=None, ics_path=None, remind_days=None)` → `(exit_code, wait_for_enter)`, `run_cli(...)`; печатает `ics_saved`/`ics_overwritten`. Без расчётов, цветов и длинных шаблонов. |
| `calcdays/cli.py` | `argparse` (`--config`, `--history-dir`, `--ics`, `--remind-days`; `--remind-days` валидируется через `ics.parse_remind_days`), `default_app_dir`/`default_history_dir`/`default_ics_path` (`sys.frozen` → папка exe; иначе корень проекта при запуске из checkout или текущая папка для установленного пакета; история по умолчанию — `<app_dir>/Dates_from_history`, `.ics` — `<app_dir>/ics/calendar.ics`), `MissingDefaultConfigError(ConfigError)` (хранит `.base`) из `find_default_config` (JSON → legacy `.py` → исключение с подсказками создать `date_calculation.json`, передать `--config` или выбрать `M`), `parse_args`, `run` (лениво импортирует `.main`, чтобы избежать цикла); `build_parser` показывает в `--help` блок `First run:` с примерами и пояснением, где искать конфиг. |
| `calcdays/domain.py` | Чистое ядро: `Event` (`EventKind.INTERVAL`/`TARGET`, `RepeatPeriod`, фабрики `Event.interval`/`Event.target`), `EventResult` (включая `occurrence_index`/`occurrence_start_date`), `RemainingStatus`, исключения, `parse_date`, `add_days`, `add_months`, `days_since`, `days_until`, `classify_remaining`, `calculate_event(s)`; расчёт повторений от исходного якоря (ближайшая актуальная итерация или последняя при прошедшем `repeat_until`). Без I/O и цветов. |
| `calcdays/config_loader.py` | `load_events_from_module(module)`, `load_events_from_json(path)`, `load_events_from_py(path)`, `load_events_from_file(path)` (выбор `.json`/legacy `.py` по расширению), `events_to_json_data(events)`, `save_events_to_json(path, events, append=False)` (атомарная запись UTF-8, при `append` валидирует существующий JSON), `TEMPLATE_CONFIG_DATA`/`create_template_config(path)` (встроенный шаблон `date_calculation_example.json`, без перезаписи существующего файла, атомарная запись) и `ConfigError`: JSON-схема `events` (`kind` interval/target + необязательные `repeat`/`repeat_interval`/`repeat_until`), legacy-списки и `target_events`, проверка атрибутов/ключей/типов/длин/повторений, сборка `domain.Event`. Без печати, `colorama` и жёсткого импорта `date_calculation.py`. |
| `calcdays/ics.py` | Экспорт iCalendar только на stdlib: `DEFAULT_REMIND_DAYS=(5,0)`, `RemindDaysError`, `parse_remind_days`/`normalize_remind_days`, `escape_text`, `fold_line` (75 октетов UTF-8), `build_calendar(results, remind_days, dtstamp)`, `write_calendar(path, content)` (атомарно, точные CRLF-байты), `export_ics(...)` → `Path`; `RRULE`, `VALARM`, стабильные `UID`, пропуск `days_until < 0`, создание родительских папок. Без печати, `colorama` и `messages`. |
| `calcdays/input_utils.py` | Ручной ввод (циклы без рекурсии): `input_start_date`, `input_target_dates`, `input_num_days`, `input_titles`, `input_descriptions`, `input_manual` (выбор `I`/`T`/`Q`) → `list[domain.Event] | None`; промпты сохранения `input_save_manual_config` (`Y`/`N`, пусто = `N`), `input_create_template_config(base_dir)` (`Y`/`N`, пусто = `N`, предложение создать `date_calculation.json` из шаблона), `input_config_path` (пусто = путь по умолчанию, `Q` = отмена; без расширения добавляется `.json`, иное расширение отклоняется с переспросом), `input_existing_config_action` (`A`/`O`/`Q`); интерактивный экспорт `input_export_ics` (`Y`/`N`, пусто = `N`) и `input_ics_path` (пусто = путь по умолчанию, `Q` = отмена; без расширения добавляется `.ics`, каталог/путь со слэшем → `calendar.ics` внутри, иное расширение отклоняется с переспросом). Без `colorama`. |
| `calcdays/messages.py` | Класс `MessageFormatter`: все тексты/форматирование (цвета, разделители, `#`-заголовки), `manual_input_warning()` (блок `CalcDays quick start` с пояснениями M/F и предупреждением, ширина рамки `=` по самой длинной строке), `create_template_config_prompt(base)`, `config_template_created(path)`, `config_create_error(error)`, блоки события `console_event_block`, `file_event_block`, `file_report`, `repeat_line`, `ics_saved(path)`, `ics_overwritten(path)`, `export_ics_prompt()`, `ics_path_prompt(default_path)`, `invalid_ics_path(path)`, `existing_ics_prompt(path)`, `invalid_ics_action(choice)` и `invalid_remind_days(error)`. |
| `calcdays/file_utils.py` | `create_output_filename(today, base_dir='Dates_from_history')` — создаёт каталог и возвращает свободный путь `output_<date>[_N].txt`; `write_report(filename, content)` — атомарная запись UTF-8 через временный файл. |
| `calcdays/logging_config.py` | Настройка `logging`: `default_log_dir`, `log_path`, `resolve_log_level`, `configure_logging(report_date, log_dir=None, level=None)`, `get_logger`, `close_logging`; файл `<app_dir>/logs/calc_days_<date>.log` в UTF-8, формат `дата время УРОВЕНЬ сообщение`, уровень из `CALCDAYS_LOG_LEVEL` (по умолчанию `INFO`). Без печати и `colorama`. |
| `date_calculation.py` | Рабочие (личные) legacy-данные пользователя; в `.gitignore`, не вшивается в exe. |
| `date_calculation.json` | Рабочие (личные) JSON-данные пользователя; в `.gitignore`, не вшивается в exe. |
| `date_calculation_example.json` | Пример JSON-конфига (interval + target) для режима `F`; в репозитории и в `datas` spec. |
| `date_calculation_example.py` | Legacy Python-пример для режима `F`; хранится в репозитории. |
| `tests/` | Юнит- и характеризационные тесты (`unittest`): домен, сообщения, ввод, файлы, логирование, конфиги, CLI, `.ics`, упаковка релизного zip, сквозной `main()`. |
| `scripts/package_release.py` | Сборка релизного архива `release-assets/calcdays-<tag>-<platform>.zip`: бинарник + `Readme.md`, `LICENSE`, `date_calculation_example.json`/`.py`; только stdlib; `--tag`, `--platform`, `--binary`, `--output-dir` (по умолчанию `release-assets`, в `.gitignore`). |
| `calcdays.spec` | Конфигурация PyInstaller (one-file exe `dist/calcdays.exe` на Windows, `dist/calcdays` на Linux/macOS): `hiddenimports` модулей `calcdays.*` и примеры в `datas`; личные конфиги не вшиваются. В git отслеживается (`.gitignore`: `*.spec` + `!calcdays.spec`). |
| `requirements.txt` | Runtime-зависимости (UTF-8): только `colorama`. |
| `requirements-build.txt` | Зависимости сборки (UTF-8): `-r requirements.txt` + PyInstaller и его зависимости (`pywin32-ctypes` под маркером `sys_platform == "win32"`). |
| `.github/workflows/tests.yml` | CI GitHub Actions: тесты на `ubuntu-latest`, `windows-latest` и `macos-latest` (Python 3.13) при push в `main`/`feature`, PR в `main` и вручную (`workflow_dispatch`). |
| `.github/workflows/release.yml` | Релиз по тегу `v*`: проверка совпадения тега с `calcdays.__version__`, тесты, сборка PyInstaller (`windows-x64`, `linux-x64`, `macos`), smoke-тест `--help`, архивы через `scripts/package_release.py`, wheel/sdist (`python -m build`), `SHA256SUMS.txt`, создание/обновление GitHub Release через `gh` с `contents: write`. |
| `CHANGELOG.md` | История версий в формате Keep a Changelog (текущая запись — `0.1.0` от 2026-12-26). |
| `Readme.md` | Публичная документация CalcDays: бейджи CI/релиза/лицензии, быстрый старт, установка из Releases (`pipx`/бинарники), форматы конфигов, `.ics`, примеры вывода, тесты, релизы/SemVer, сборка. |
| `refactor.txt` | Черновик/заметки, в `.gitignore`. |

## Слои и зависимости

Все модули приложения лежат в пакете `calcdays/` и импортируют друг друга относительными
импортами (`from . import domain`, `from .messages import MessageFormatter`).

- `calcdays/domain.py` — нижний слой: не импортирует другие модули проекта, не печатает, не читает ввод/файлы,
  не использует `colorama`; валидирует инварианты `Event` в `__post_init__`.
- `calcdays/messages.py` — только тексты и форматирование; зависит от `domain` и `colorama`;
  `repeat_line(event)` возвращает `(console_msg, file_msg)` для строки `Repeats: ...` или `None`
  для одноразовых событий; не выполняет
  расчётов и файлового I/O. `console_event_block(result, index=None, total=None, width=None)` и
  `file_event_block(result, index=None, total=None, width=None)` добавляют префикс `[index/total]`
  только при `total > 1`; `width` (по умолчанию ширина по своему заголовку) задаёт общую ширину
  блока; `file_report(results, width=None)` нумерует все блоки сам и по умолчанию берёт
  `report_block_width(results)` (максимум из 80 и длины самого длинного `[N/M] title` + 8).
  Описание в консоли (`event_description`) и файле (`description_file`) форматируется одинаково:
  `Description: ` на первой строке, продолжение с отступом 13 пробелов, явные `\n` сохраняются,
  предложения (`[.!?]` + пробел) начинаются с новой строки, длинные строки переносятся по словам
  на ширину `block_width - 13` (`textwrap`, без разрыва слов/дефисов); пустое описание — `NONE`.
- `calcdays/config_loader.py` — чтение/валидация JSON и legacy `.py`, возвращает `list[domain.Event]`, а также
  сериализация/атомарная запись JSON (`events_to_json_data`, `save_events_to_json`) и встроенный шаблон
  конфига (`TEMPLATE_CONFIG_DATA`, `create_template_config`);
  зависит от `domain`; не печатает и не импортирует `colorama`/`date_calculation.py`.
- `calcdays/input_utils.py` — интерактивный ввод, промпты сохранения ручного конфига, создания шаблона конфига
  и экспорта `.ics`; использует
  `domain.parse_date` и `MessageFormatter`; не импортирует `colorama` и не использует рекурсию для
  повторов.
- `calcdays/file_utils.py` — только файловые операции отчётов (stdlib); не печатает и не импортирует `colorama`.
- `calcdays/ics.py` — сериализация и атомарная запись `.ics` (stdlib), зависит от `domain` и `__version__`; не печатает, не импортирует `colorama`/`messages`; валидирует `--remind-days` (`RemindDaysError`).
- `calcdays/logging_config.py` — настройка стандартного `logging` для файлового лога; использует `cli.default_app_dir`
  для пути по умолчанию; не печатает и не импортирует `colorama`.
- `calcdays/cli.py` — разбор аргументов и пути по умолчанию; зависит от `config_loader` и `ics`; `main` импортируется
  лениво внутри `run()`.
- `calcdays/main.py` — оркестрация: меню, сбор событий, расчёт через `domain`, рендер/запись отчёта,
  опциональный экспорт `.ics` и преобразование ошибок в сообщения. Не содержит расчётов дней, цветовых констант и длинных f-строк.
- корневой `main.py` и `calcdays/__main__.py` — только точки входа, логики не содержат.

## Команды

Из корня репозитория (Windows / PowerShell):

```powershell
# Установка пакета и runtime-зависимостей (editable)
.venv\Scripts\python.exe -m pip install -e .

# Справка
.venv\Scripts\python.exe -m calcdays --help
.venv\Scripts\python.exe main.py --help

# Запуск
.venv\Scripts\python.exe -m calcdays
.venv\Scripts\python.exe -m calcdays --config date_calculation_example.json --history-dir reports
.venv\Scripts\python.exe -m calcdays --config date_calculation_example.json --ics calendar.ics --remind-days 5,0
.venv\Scripts\python.exe main.py --config date_calculation_example.py --history-dir reports

# Тесты
.venv\Scripts\python.exe -m unittest discover -s tests -v

# Сборка exe
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.venv\Scripts\python.exe -m PyInstaller calcdays.spec
# упаковка релизного архива (пример для Windows)
.venv\Scripts\python.exe scripts\package_release.py --tag v0.1.0 --platform windows-x64 --binary dist\calcdays.exe
```

Linux/macOS (bash, с активированным `.venv`):

```bash
python -m pip install -e .
python -m calcdays --help
python -m unittest discover -s tests -v
python -m pip install -r requirements-build.txt
python -m PyInstaller calcdays.spec
```

- Запускайте тесты именно из корня проекта: тестовые модули импортируют `calcdays` из checkout.
- `python -m unittest discover -s tests -t .` не сработает — в `tests/` нет `__init__.py`.
- После сборки появляются `build/` и `dist/`; `dist/calcdays.exe` (Windows) или `dist/calcdays`
  (Linux/macOS) — готовый бинарник; сборка выполняется на целевой ОС.
- `date_calculation_example.json`/`.py` — примеры для `--config`; по умолчанию без аргументов
  ищутся `date_calculation.json`, затем `date_calculation.py`.
- Прогон релиза: поднять `__version__` в `calcdays/__init__.py` и запись в `CHANGELOG.md`,
  закоммитить, поставить тег `vX.Y.Z` (совпадает с версией) и запушить его — workflow
  `.github/workflows/release.yml` создаст GitHub Release с бинарниками, wheel/sdist и
  `SHA256SUMS.txt`. PyPI пока не публикуется.

## Поток данных

1. `main(today=None, config_path=None, history_dir=None, ics_path=None, remind_days=None)` создаёт `MessageFormatter`, один раз определяет дату (`today = date.today()`,
   если не передана) и настраивает файловый лог `logging_config.configure_logging(today)`;
   заранее нормализует `remind_days` (`ics.DEFAULT_REMIND_DAYS` при `None`);
   `select_mode(msg)` один раз печатает `manual_input_warning()` и спрашивает режим
   (`M`/`F`/`Q`) в цикле до валидного ввода (`.strip().upper()`), при ошибке печатает `invalid_input`
   с исходным регистром введённого текста. Выход по `Q` печатает `exiting()` и возвращает `(0, False)`.
   В лог пишутся старт и дата расчёта, выбранный режим, путь конфига, число событий, путь отчёта,
   путь `.ics` (если был экспорт), обработанные ошибки и выходы; `logging_config.close_logging()`
   вызывается в `finally`.
2. Режим `M`: `manual_mode_notice`, затем `collect_events("M")` → `input_manual()` печатает
   `manual_quit_hint()`, спрашивает тип события (`I`/`T`/`Q`) и возвращает `list[domain.Event]`
   либо `None` при `Q`. Для `I` — четыре списка равной длины (иначе повтор с начала); для `T` —
   `target_dates`, `titles`, `descriptions` равной длины. Ошибки формата дат/чисел переспрашиваются.
   После непустых событий `maybe_save_manual_config`: `input_save_manual_config` (`Y`/`N`, пусто =
   `N`), при `Y` — `input_config_path` (пусто = `<app_dir>/date_calculation.json`, `Q` = отмена;
   путь без расширения получает `.json`, путь с другим расширением отклоняется и переспрашивается),
   при существующем файле — `input_existing_config_action` (`A` = дополнить, `O` = перезаписать,
   `Q` = отмена); запись через `config_loader.save_events_to_json` в схеме `{"events": [...]}`
   (UTF-8, атомарно; `description` пишется всегда). `--config` путь сохранения по умолчанию не меняет.
   Ошибка сохранения (`ConfigError`/`OSError`) печатается `config_save_error`, логируется, отчёт
   всё равно формируется, `main()` возвращает `(1, True)`.
3. Режим `F`: `collect_events("F", config_path)` берёт явный путь или `cli.find_default_config()`
   (`date_calculation.json` → legacy `date_calculation.py` в папке exe/корне проекта/текущей папке) и вызывает
   `config_loader.load_events_from_file(path)`: `.json` — схема `{"events": [...]}` с `kind`
   `"interval"`/`"target"`, `.py` — прежние списки `start_dates`/`num_days_list`/`titles`/`descriptions`
   и необязательный `target_events`. Если при поиске по умолчанию (`config_path is None`) конфига нет,
   `find_default_config` бросает `MissingDefaultConfigError`, `main()` спрашивает
   `input_create_template_config(error.base)` (`Y`/`N`, пусто = `N`): при `Y` создаёт
   `<base>/date_calculation.json` через `config_loader.create_template_config`, печатает
   `config_template_created`, логирует `Config template created: <path>` и возвращает `(0, True)`;
   ошибка создания (`ConfigError`/`OSError`) — `config_create_error` в консоль и лог, `(1, False)`;
   при `N`/пустом вводе исключение уходит в общий `ConfigError`. Явный отсутствующий `--config`
   никогда не предлагает создать файл. `ConfigError`/`InvalidDateError` печатаются через
   `MessageFormatter` и завершают сценарий без traceback.
4. `render_and_save(events, today, msg, history_dir=None)`: `domain.calculate_events(events, today)` →
   `block_width = msg.report_block_width(results)` → `msg.file_report(results, width=block_width)`
   (рендер до записи; нумерует блоки `[N/M]`; описания переносятся по ширине блока) → база отчётов
   `history_dir` или `cli.default_history_dir()` (`<app_dir>/Dates_from_history`) →
   `file_utils.create_output_filename(today, base_dir=...)` →
   `file_utils.write_report(name, content)` → запись в лог пути отчёта → печать
   `msg.console_event_block(result, index=index, total=len(results), width=block_width)` для каждого
   результата → возврат `results`. После отчёта `maybe_export_ics(results, msg, ics_path=..., remind_days=...)`:
   если `ics_path` задан (`--ics PATH`) — сразу экспортирует; иначе спрашивает `input_export_ics()` (пусто = `N`),
   при `N` логирует `ICS calendar export skipped`, при `Y` — `input_ics_path(cli.default_ics_path())`
   (`None` при `Q` → лог `ICS calendar export cancelled`); если выбранный файл уже существует,
   `input_existing_ics_action(export_path)` (`Q` → лог `ICS calendar export cancelled: <path>`, иначе
   `O` — перезапись). Экспорт `ics.export_ics(...)` (пишутся только
   `results` с `days_until >= 0`), в лог пишется `ICS calendar saved: <path>` или
   `ICS calendar overwritten: <path>` при замене существующего файла, в консоль — `msg.ics_saved(path)`
   или `msg.ics_overwritten(path)`.
   `main()` возвращает `(exit_code, wait_for_enter)`: успешный отчёт — `(0, True)`, успешный отчёт
   с ошибкой сохранения ручного конфига — `(1, True)`, созданный шаблон конфига — `(0, True)`,
   выход по `Q` — `(0, False)`, ошибки `ConfigError`/`InvalidDateError`/`DateOverflowError`/`OSError`
   и `KeyboardInterrupt`/`EOFError` — сообщение через `MessageFormatter`, `(1, False)` и без traceback;
   неверные `remind_days` при прямом вызове `main()` дают `invalid_remind_days` и `(1, False)`.
   `run_cli()` ждёт Enter только при `wait_for_enter`; корневой `main.py` и `calcdays/__main__.py`
   вызывают `raise SystemExit(run())`, а `calcdays/cli.py` — `sys.exit(run())`.
5. Для каждого `EventResult`: `target_date` (для `TARGET` — сама целевая дата),
   `days_since_start` (`None` для `TARGET`), `days_until` (дней до/после целевой даты),
   `status` (`SOON`/`LONG`/`PASSED`); весь текст консоли и файла формирует `MessageFormatter`
   из `EventResult` (`Target date ...` для `TARGET` вместо строк `You selected`/`Next payment date`).

## Соглашения

- Пользовательские строки и форматирование держите в `MessageFormatter` (`calcdays/messages.py`); для сообщений,
  различающихся в консоли и файле, возвращайте кортеж `(console_msg, file_msg)`.
- Цвета — `colorama.Fore`/`Style`; в файл цветовые коды не пишутся (см. `create_hash_symbols`, `*_file`-методы).
- Тексты интерфейса — на английском; комментарии в коде — на английском/русском (исторически смешаны).
- Тесты добавляйте в `tests/` в стиле существующих: классы `unittest.TestCase`,
  ввод мокается через `patch('builtins.input', return_value=...)`, функции ввода — через `patch('calcdays.input_utils.<func>', ...)`.
  Для фиксированной даты передавайте её явно: `main(today=date(...))` и
  `file_utils.create_output_filename(today)` (см. `tests/test_main_flow.py`); патчить `date.today()` не нужно.
  Для тестов отчётов используйте временную директорию (`tempfile.TemporaryDirectory`), чтобы не
  создавать артефакты в рабочем дереве. Тесты `main()`/`cli.run()`, которые пишут лог, патчат
  `logging_config.default_log_dir` на временный каталог и закрывают обработчики
  (`logging_config.close_logging()`), чтобы не создавать `logs/` в проекте и не держать файл открытым
  на Windows.
- `calcdays/domain.py` не должен импортировать `colorama`, печатать, читать ввод или файлы; `Event`
  валидирует инварианты `INTERVAL`/`TARGET` в `__post_init__`, поэтому некорректный объект не создать молча.
- `calcdays/input_utils.py` не импортирует `colorama`: все промпты и ошибки ввода берёт из `MessageFormatter`,
  использует `domain.parse_date` для дат и переспрашивает в цикле (без рекурсии).
- `calcdays/config_loader.py`, `calcdays/file_utils.py` и `calcdays/ics.py` не печатают и не импортируют `colorama`;
  `calcdays/main.py` не содержит расчётов дней, цветовых констант и длинных f-строк — только оркестрацию.
- `calcdays/ics.py` использует только stdlib; в тестах `tests/test_ics.py` передавайте явный `dtstamp` для
  детерминированного `DTSTAMP`, а `.ics` с CRLF читайте как bytes или с `newline=""` (на Windows
  обычный `read_text()` превращает `\r\n` в `\n`).
- `calcdays/logging_config.py` не печатает и не использует `colorama`; `calcdays/main.py` и `collect_events`/`render_and_save`
  берут логгер через `logging_config.get_logger()`, консольный вывод не меняется.
- При добавлении нового модуля, который импортируется в рантайме, добавьте его в `hiddenimports` в `calcdays.spec`.
- Не коммитьте личные `date_calculation.py`, `date_calculation.json`, а также `Dates_from_history/`,
  `logs/`, `ics/`, `release-assets/`, `refactor.txt`, `.venv/`, `build/`, `dist/` (исключение — отслеживаемый `calcdays.spec`).
- Версию меняйте по SemVer одновременно в `calcdays/__init__.py` и `CHANGELOG.md`; тег релиза — `v<version>`, иначе job `test` в `release.yml` упадёт до сборки. `scripts/package_release.py` не импортирует пакет и не печатает ничего кроме `Created <path>`.
- Все текстовые файлы, включая `requirements*.txt`, сохраняйте в UTF-8 (LF; git `core.autocrlf`
  может делать CRLF в рабочем дереве Windows).
- Код и тесты должны оставаться кроссплатформенными: пути — через `pathlib`/`os.path`, не
  завязываться на `os.linesep`/`\r\n` и Windows-пути; изменения проверяются CI на Ubuntu, Windows и macOS.

## Подводные камни

- `domain.parse_date` требует строгий `YYYY-MM-DD`; компактный `YYYYMMDD` отклоняется.
  Ручной ввод возвращает даты нормализованными через `.isoformat()` (например `2025-1-1` → `2025-01-01`).
- `domain.add_days` при переполнении бросает `DateOverflowError`, а не возвращает `None`.
- `TARGET`-события не имеют `start_date`/`num_days`; `EventResult.days_since_start` для них `None`.
  В legacy `.py` конфиге порядок результата: сначала интервальные события, затем `target_events`;
  в JSON порядок элементов `events` сохраняется как задан.
- `main()` берёт `today = date.today()` один раз (если не передан аргумент) и передаёт его и в расчёт,
  и в `create_output_filename(today)`, так что дата отчёта и расчёта совпадают.
- По умолчанию отчёты пишутся в `<app_dir>/Dates_from_history/YYYY-MM-DD/` (не в текущую рабочую
  директорию); `--history-dir PATH` заменяет `Dates_from_history`, поэтому отчёты попадают в
  `PATH/YYYY-MM-DD/...`, а не в `PATH/Dates_from_history/...`.
- При поиске конфига по умолчанию `date_calculation.json` имеет приоритет над legacy
  `date_calculation.py`; если JSON найден, но битый/неверной схемы, будет `ConfigError` без
  переключения на `.py`. Явный `--config` читается по расширению (`.json` или `.py`), ошибки
  схемы/JSON/типов/дат дают `ConfigError` или `InvalidDateError` без traceback. Если при поиске
  по умолчанию файла нет, предлагается создать `date_calculation.json` из встроенного шаблона
  (`create_template_config` не перезаписывает существующий файл, пишет атомарно); шаблон совпадает
  с `date_calculation_example.json` (проверяется тестом). Явный `--config` с отсутствующим файлом
  шаблон не создаёт.
- JSON строгий: корень — объект только с `events`; у события обязателен `kind` (`interval`/`target`);
  неизвестные/отсутствующие поля, неверные типы, `num_days` как `bool`, неверные даты и неверные
  поля повторений (`repeat` не из списка, `repeat_interval` не положительное целое,
  `repeat_until` раньше первого события или без `repeat`) отклоняются с указанием индекса события и
  поля. Legacy `.py` загружается по пути через `importlib`, ошибки выполнения оборачиваются в
  `ConfigError`; неверные даты legacy-списков дают `InvalidDateError`; повторений в legacy нет.
- У повторяющихся событий `EventResult.event` остаётся исходным событием, `target_date` — выбранная
  итерация, `occurrence_index` — её 0-based индекс, `occurrence_start_date` — дата старта итерации
  для `interval` (для `target` — `None`). `repeat_until` включительно; если серия закончилась до
  сегодня, берётся последняя итерация со статусом `PASSED`.
- `file_utils.create_output_filename` требует `today` и сам файл не создаёт; `write_report` пишет
  атомарно через временный файл в том же каталоге. При ошибках конфига/даты/переполнения/записи отчёт
  не остаётся частично записанным.
- Лог пишется в `<app_dir>/logs/calc_days_<today>.log` (для frozen exe `<app_dir>` — папка exe),
  дописывается при повторных запусках в ту же дату; уровень задаёт `CALCDAYS_LOG_LEVEL` (неизвестное
  значение откатывается к `INFO`). Ошибка настройки лога (`OSError`) не ломает запуск — программа
  продолжает без файлового лога. `main()` закрывает обработчики лога в `finally`.
- Неверный ввод режима/типа события показывается в сообщении в исходном регистре (после `strip`),
  например `ggfdgfd` → `Invalid input choice(ggfdgfd).`; валидация при этом регистронезависимая.
- Пауза `Press "Enter" for exit...` показывается только после успешно сформированного отчёта
  или создания шаблона конфига (`wait_for_enter=True`); выход по `Q`, ошибки и прерывание ввода
  завершаются без неё.
- `.ics` создаётся после отчёта по интерактивному запросу `Y` (пусто = `N`) или сразу при явном
  `--ics PATH` (путь к файлу, не папка). Путь по умолчанию — `<app_dir>/ics/calendar.ics`; при вводе
  пути без расширения добавляется `.ics`, относительные пути (включая голое имя) разрешаются внутри
  `<app_dir>/ics`, существующий каталог или путь со слэшем → `calendar.ics` внутри него, `Q` отменяет
  экспорт; если интерактивно выбранный файл уже существует, спрашивается `O` (перезаписать) или `Q`
  (отменить), явный `--ics` перезаписывает без вопроса; родительские каталоги создаются автоматически,
  запись атомарная через временный файл в том же каталоге. `--remind-days`
  по умолчанию `5,0`; CLI отклоняет неверные значения через argparse (код 2), прямой вызов `main()`
  с неверным `remind_days` даёт `invalid_remind_days` и `(1, False)`. Ошибка записи `.ics` (`OSError`)
  обрабатывается общим `File error` без traceback; уже сформированный текстовый отчёт остаётся на диске.
- В `.ics` попадают только `EventResult` с `days_until >= 0` (актуальные/будущие); прошедшие
  одноразовые события и завершившиеся повторяющиеся серии пропускаются, нумерация `[N/M]` в отчёте
  при этом не меняется. Для повторяющихся событий `DTSTART` — исходный якорь (`first_target_date`),
  `RRULE` — `FREQ`/`INTERVAL`/`UNTIL=YYYYMMDD`, для monthly/quarterly с якорем 31-го добавляется
  `BYMONTHDAY=-1`, для yearly 29 февраля — `BYMONTH=2;BYMONTHDAY=-1`; для остальных дат (например,
  29/30 в коротких месяцах) календарь может пропускать несуществующие даты по правилам RFC 5545.
  `DTEND` = следующий день (для `9999-12-31` опускается), строки складываются по 75 октетов UTF-8
  без разрыва символов, UID — `sha256` от `kind|anchor|title` с суффиксами `-2` для дублей в рамках файла.
- `calcdays.spec` должен включать `calcdays.ics` в `hiddenimports` (уже добавлено).
- В рабочем дереве могут быть незакоммиченные правки пользователя — не откатывайте и не перезаписывайте их без явной просьбы.
