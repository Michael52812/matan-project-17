# Вариант 17. Тарифы облачного хранилища

Односторонние пределы и непрерывность функции стоимости исходящего трафика. Расчёт по точному объёму и с округлением до целого гигабайта вверх.

## Запуск

Python 3.11 или 3.12. Команды выполняются из корневой папки проекта.

```bash
python -m pip install -r requirements.txt
python variant17.py
```

В Linux и macOS вместо `python` можно использовать `python3`, в Windows — `py`.

## Файлы

| Файл | Содержание |
| --- | --- |
| [variant17.py](variant17.py) | Расчёты, численный эксперимент и построение графиков |
| [requirements.txt](requirements.txt) | Версии NumPy и Matplotlib |
| [data/tariff.csv](data/tariff.csv) | Параметры тарифа |
| [data/volumes.csv](data/volumes.csv) | Объёмы трафика и результаты ручных расчётов |

Источник данных — «Проектные задания по дисциплине „Математический анализ“», вариант 17, стр. 18.

## Результаты

При запуске программа обновляет таблицы в `tables/` и графики в `grafiki/`.

| Расчёт | Таблица | График |
| --- | --- | --- |
| Стоимость трафика | [01_cost.csv](tables/01_cost.csv) | [Стоимость](grafiki/01_cost.png) |
| Односторонние пределы при 10 ГБ | [02_limits.csv](tables/02_limits.csv) | |
| Средняя цена гигабайта | [03_average.csv](tables/03_average.csv) | [Средняя цена](grafiki/02_average.png) |
| Округление объёма вверх | [04_rounding.csv](tables/04_rounding.csv) | [Сравнение тарифов](grafiki/03_rounding.png) |
| Непрерывный тариф | [05_continuity.csv](tables/05_continuity.csv) | |
