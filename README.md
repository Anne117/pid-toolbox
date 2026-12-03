# pidtool

Небольшие утилиты для схем P&ID в CSV: визуализация, синтетика, статистика и структурные проверки.

```bash
python3 pidtool.py check examples/pid.csv      # проверки, exit 1 при проблемах
python3 pidtool.py stats examples/pid.csv      # компоненты, степени, изолированные узлы
python3 pidtool.py graph examples/pid.csv -o graph.dot --format svg
python3 pidtool.py mock --loops 4 --seed 1 -o mock.csv
```

## Команды

| Команда | Что делает |
|---|---|
| `check` | висячие связи, петли, контуры без датчика/клапана; exit 1 при находках |
| `stats` | число узлов и связей, компоненты связности, топ степеней, изолированные узлы |
| `graph` | DOT-файл; при установленном Graphviz сразу SVG/PNG |
| `mock` | синтетическая схема из контуров pump→valve→sensor→controller |

CSV: `tag,kind,src,dst`; типы `sensor, controller, valve, pump, pipe, other`.

## Зачем

Быстро посмотреть схему, проверить её перед сдачей в HAZOP/MOC, сгенерировать тестовые данные для пайплайнов и нарисовать граф без ручной работы.

## Тесты

```bash
python -m pytest tests -q
```

Покрыто: чистая схема, битая (петля + висячая связь), статистика, DOT-вывод, генератор.

## Ограничения

- Graphviz не обязателен: без него команда `graph` пишет только `.dot`.
- `mock` создаёт структурно корректные схемы; для проверки ошибок используйте `--add-orphan`.
- Это не замена P&ID-редактору и не расчётная программа.

## Лицензия

MIT © 2026 Anne (Anne117)
