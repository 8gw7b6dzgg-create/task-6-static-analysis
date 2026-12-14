# Домашнее задание 6. Статический анализ и CI

Для полного запуска нужны Python 3.12, Java 21 и доступный порт 7000.
Из каталога проекта выполните команды в активированном виртуальном окружении.

```bash
python -m pip install -r requirements-ci.txt
python scripts/check.py
```

Скрипт создаёт `reports/factual.md`. [Локальные результаты](reports/LOCAL.md)
и [аналитический отчёт](reports/ANALYTICAL.md) входят в комплект. Workflow
находится в `.github/workflows/static-analysis.yml`.
