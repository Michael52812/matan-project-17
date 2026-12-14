import csv
from decimal import Decimal as D
from math import ceil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
TABLES = ROOT / "tables"


def read_rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_table(name, columns, rows):
    TABLES.mkdir(exist_ok=True)
    with (TABLES / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow(format(v, "f") if isinstance(v, D) else v for v in row)


def check(ok, message):
    if not ok:
        raise ValueError(f"Ошибка проверки. {message}")


tariff, = read_rows("tariff.csv")
FREE = D(tariff["free_gb"])
BOUNDARY = D(tariff["boundary_gb"])
FEE = D(tariff["fixed_usd"])
RATE1 = D(tariff["rate1_usd_per_gb"])
BASE2 = D(tariff["base2_usd"])
RATE2 = D(tariff["rate2_usd_per_gb"])
TARGET = D(tariff["target_usd_per_gb"])


def volume(x):
    x = D(str(x))
    if not x.is_finite() or x < 0:
        raise ValueError("Нужен конечный неотрицательный объём")
    return x


def cost(x):
    x = volume(x)
    if x <= FREE:
        return D(0)
    if x <= BOUNDARY:
        return FEE + RATE1 * (x - FREE)
    return BASE2 + RATE2 * (x - BOUNDARY)


def rounded_cost(x):
    return cost(ceil(volume(x)))


def average(x):
    x = volume(x)
    if x == 0:
        raise ValueError("Средняя цена определена только при x > 0")
    return cost(x) / x


def continuous_cost(x):
    x = volume(x)
    if x <= FREE:
        return D(0)
    if x <= BOUNDARY:
        return RATE1 * (x - FREE)
    return RATE1 * (BOUNDARY - FREE) + RATE2 * (x - BOUNDARY)


def experiment():
    check((FREE, BOUNDARY, FEE, RATE1, BASE2, RATE2, TARGET) ==
          (10, 100, 5, D("0.09"), D("13.1"), D("0.07"), D("0.08")),
          "Параметры тарифа должны соответствовать условию варианта 17.")
    check(cost(BOUNDARY) == BASE2, "Ветви исходного тарифа не сходятся при 100 ГБ.")
    rows = []
    print("Объём, ГБ     Стоимость, $")
    for item in read_rows("volumes.csv"):
        x = volume(item["x_gb"])
        expected = D(item["manual_cost_usd"])
        result = cost(x)
        print(f"{x:9f}     {result:12f}")
        check(result == expected, f"Стоимость при {x} ГБ расходится с ручным расчётом.")
        rows.append((x, expected, result, result - expected, rounded_cost(x)))
    check([row[0] for row in rows] == [5, 10, D("10.001"), 50, 100, 500],
          "В таблице должны быть все шесть объёмов из задания по возрастанию.")
    write_table("01_cost.csv",
                ["x_gb", "manual_usd", "cost_usd", "difference_usd", "rounded_volume_cost_usd"],
                rows)

    print("\n         h      C(10-h)      C(10+h)     C(10+h)-5")
    rows = []
    for k in range(1, 7):
        h = D(10) ** (-k)
        left, right = cost(FREE - h), cost(FREE + h)
        print(f"{h:10f} {left:12f} {right:12f} {right - FEE:13f}")
        check(left == 0 and right - FEE == RATE1 * h, f"Ошибка около 10 ГБ при h = {h}.")
        rows.append((h, left, right, right - FEE))
    write_table("02_limits.csv",
                ["h_gb", "cost_left_usd", "cost_right_usd", "right_minus_fee_usd"], rows)

    threshold = (BASE2 - RATE2 * BOUNDARY) / (TARGET - RATE2)
    print(f"\nПорог на платном участке равен {threshold:f} ГБ")
    check(threshold == 610 and average(10) == 0, "Неверно вычислен порог.")
    check(average(609) > TARGET == average(610) > average(611), "Неверные значения P(x) около 610 ГБ.")
    rows = []
    for x in (5, 10, D("10.001"), 50, 100, 500, 609, 610, 611, 1000, 1000000):
        price = average(x)
        print(f"x = {x!s:>7} ГБ     P(x) = {price:.9f} $/ГБ")
        check((price <= TARGET) == (x <= FREE or x >= threshold), f"Неверный порог при x = {x}.")
        rows.append((x, cost(x), price, int(price <= TARGET)))
    write_table("03_average.csv", ["x_gb", "cost_usd", "price_usd_per_gb", "at_most_target"], rows)

    h = D("0.000001")
    check(cost(BOUNDARY - h) == BASE2 - RATE1 * h and
          cost(BOUNDARY + h) == BASE2 + RATE2 * h, "Ошибка расчёта тарифа около 100 ГБ.")
    rows = []
    for n in range(1, 151):
        left, value, right = rounded_cost(n - h), rounded_cost(n), rounded_cost(n + h)
        jump = right - value
        check(left == value == cost(n), f"Неверная левая граница при n = {n}.")
        if n < FREE:
            expected = D(0)
        elif n == FREE:
            expected = FEE + RATE1
        elif n < BOUNDARY:
            expected = RATE1
        else:
            expected = RATE2
        check(jump == expected, f"Неверная величина скачка при n = {n}.")
        rows.append((n, left, value, right, jump))
    write_table("04_rounding.csv", ["n_gb", "left_usd", "at_n_usd", "right_usd", "jump_usd"], rows)

    check(continuous_cost(10) == 0 and continuous_cost(100) == D("8.1"),
          "Неверный базовый платёж исправленного тарифа.")
    rows = []
    for x in (FREE, BOUNDARY):
        left, value, right = continuous_cost(x - h), continuous_cost(x), continuous_cost(x + h)
        check(left <= value <= right and right - left <= 2 * h * RATE1,
              f"Ошибка расчёта непрерывного тарифа около {x} ГБ.")
        for t in (x - h, x, x + h):
            rows.append((x, t, cost(t), continuous_cost(t)))
    write_table("05_continuity.csv", ["boundary_gb", "x_gb", "cost_usd", "continuous_cost_usd"], rows)
    print("\nВсе проверки пройдены. Таблицы сохранены в", TABLES)


BLUE, RED, TEAL, INK = "#1859B7", "#C44924", "#007669", "#192F48"


def axes_style(ax, ylabel):
    ax.set_xlabel("Трафик x, ГБ")
    ax.set_ylabel(ylabel)
    ax.grid(color="#DDE5ED", linewidth=0.65)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0, pad=5)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, pos: f"{y:g}".replace(".", ",")))


def point(ax, x, y, color, filled=True, size=6):
    ax.plot(x, y, "o", ms=size, markeredgewidth=1.4, markeredgecolor=color,
            markerfacecolor=color if filled else "white", clip_on=False, zorder=5)


def cost_plot():
    fig, ax = plt.subplots(figsize=(7.4, 2.85), layout="constrained")
    ax.plot([0, 10], [0, 0], color=BLUE, label="Стоимость C(x)")
    ax.plot([10, 100, 150], [5, cost(100), cost(150)], color=BLUE)
    point(ax, 10, 0, BLUE)
    point(ax, 10, 5, BLUE, False)
    point(ax, 100, 13.1, TEAL)
    ax.text(15, 0.1, "C(10) = 0", color=BLUE, va="center")
    ax.text(6, 9.0, "Предел справа 5 $", color=BLUE)
    ax.text(97, 14.1, "C(100) = 13,10 $", ha="right", color=TEAL)
    ax.set(xlim=(0, 150), ylim=(-0.9, 18), xticks=[0, 10, 25, 50, 75, 100, 125, 150],
           yticks=[0, 5, 10, 15])
    axes_style(ax, "Стоимость, $")
    ax.legend(loc="upper left")
    return fig


def comparison_plot():
    fig, (main, zoom) = plt.subplots(1, 2, figsize=(7.4, 3.18), layout="constrained")
    main.plot([0, 10], [0, 0], color=BLUE, lw=3, label="C(x)")
    main.plot([0, 10], [0, 0], color=RED, ls="--", lw=1.5)
    point(main, 10, 0, BLUE, size=5)
    for ax in (main, zoom):
        ax.plot([10, 15], [5, cost(15)], color=BLUE)
        point(ax, 10, 5, BLUE, False, size=5)
        for n in range(11, 16):
            y = float(rounded_cost(n))
            ax.plot([n - 1, n], [y, y], color=RED, lw=1.6,
                    label="C(⌈x⌉)" if n == 11 else None)
            if ax is zoom:
                point(ax, n - 1, y, RED, False, 5)
                point(ax, n, y, RED, True, 4)
    main.set(xlim=(0, 15), ylim=(-0.28, 6.1), xticks=[0, 5, 10, 15],
             yticks=[0, 1, 2, 3, 4, 5, 6], title="Весь диапазон")
    zoom.set(xlim=(9.85, 15.15), ylim=(4.97, 5.5), xticks=range(10, 16),
             yticks=[5, 5.09, 5.18, 5.27, 5.36, 5.45], title="Платный участок крупнее")
    axes_style(main, "Стоимость, $")
    axes_style(zoom, "Стоимость, $")
    main.legend(loc="upper left")
    return fig


def average_plot():
    fig, (main, zoom) = plt.subplots(1, 2, figsize=(7.4, 3.35), layout="constrained",
                                   gridspec_kw={"width_ratios": [1.32, 1]})
    for ax, start in [(main, 10), (zoom, 400)]:
        x = np.linspace(start, 1000, 1981)
        y = [float(average(t)) if t > 10 else 0.5 for t in x]
        ax.plot(x, y, color=BLUE, label="P(x)")
        ax.axhline(0.08, color=RED, ls="--", lw=1.4, label="Порог 0,08")
        ax.axhline(0.07, color=TEAL, ls=":", lw=1.8, label="Предел 0,07")
        point(ax, 610, 0.08, RED, size=5)
        axes_style(ax, "Средняя цена, $/ГБ")
    point(main, 10, 0, BLUE)
    point(main, 10, 0.5, BLUE, False)
    main.set(xlim=(10, 1000), ylim=(-0.016, 0.54), xticks=[10, 250, 500, 750, 1000],
             yticks=[0, 0.1, 0.2, 0.3, 0.4, 0.5], title="Весь диапазон")
    main.legend(loc="upper right")
    zoom.set(xlim=(400, 1000), ylim=(0.068, 0.089), xticks=[400, 610, 800, 1000],
             yticks=[0.07, 0.075, 0.08, 0.085], title="Окрестность порога")
    zoom.vlines(610, 0.068, 0.08, ls=":", lw=1.2, color=RED)
    zoom.text(645, 0.0814, "610 ГБ", color=RED, weight="bold")
    return fig


def save_plots():
    folder = ROOT / "grafiki"
    folder.mkdir(exist_ok=True)
    style = {"font.size": 10, "axes.titlesize": 10.5, "axes.titleweight": "bold",
             "axes.titlepad": 9, "axes.edgecolor": "#95ABC1", "axes.labelpad": 5,
             "axes.labelcolor": INK, "text.color": INK, "ytick.color": INK,
             "xtick.color": INK, "lines.linewidth": 2.2, "legend.frameon": False}
    with plt.rc_context(style):
        for name, plot in [("01_cost", cost_plot), ("02_average", average_plot),
                           ("03_rounding", comparison_plot)]:
            fig = plot()
            fig.savefig(folder / (name + ".png"), dpi=300, facecolor="white")
            plt.close(fig)
    print("Рисунки сохранены в", folder)


if __name__ == "__main__":
    experiment()
    save_plots()
