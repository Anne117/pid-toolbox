# pidtool

[![ci](https://github.com/Anne117/pid-toolbox/actions/workflows/ci.yml/badge.svg)](https://github.com/Anne117/pid-toolbox/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Small CLI utilities for P&ID drawings stored as CSV: render a graph, generate test data,
print statistics and run structural checks.

```bash
python3 pidtool.py check examples/pid.csv      # findings, exit 1 on problems
python3 pidtool.py stats examples/pid.csv      # components, degrees, isolated nodes
python3 pidtool.py graph examples/pid.csv -o graph.dot --format svg
python3 pidtool.py mock --loops 4 --seed 1 -o mock.csv
```

## Commands

| Command | What it does |
|---|---|
| `check` | dangling edges, self-loops, loops without a sensor or valve; exit 1 on findings |
| `stats` | node/edge counts, connected components, top degrees, isolated nodes |
| `graph` | writes DOT; renders SVG/PNG when Graphviz is installed |
| `mock` | synthetic drawing of pump→valve→sensor→controller loops |

CSV: `tag,kind,src,dst`; kinds `sensor, controller, valve, pump, pipe, other`.

## Why

A quick way to look at a drawing, check it before HAZOP/MOC review, generate data for
pipeline tests, and draw the graph without manual work.

## Tests

```bash
python -m pytest tests -q
```

Covered: clean drawing, broken drawing (self-loop + dangling edge), statistics, DOT
output, generator round-trip.

## Limitations

- Graphviz is optional: without it `graph` writes only `.dot`.
- `mock` produces structurally valid drawings; use `--add-orphan` to inject a fault.
- Not a P&ID editor and not a process simulator.

## Кратко по-русски

Набор утилит для схем P&ID в CSV: проверка структуры, статистика графа, отрисовка в DOT/SVG
и генератор синтетических схем для тестов. Без зависимостей, кроме опционального Graphviz.

## License

MIT © 2026 Anne (Anne117)
