# -*- coding: utf-8 -*-
"""步骤三：绘制 Top5 出版社饼图和图书价格区间柱形图。"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _load_cleaned_data(base_dir):
    cleaned_path = base_dir / "analysis_output" / "线上书籍数据_清洗后.csv"
    if not cleaned_path.exists():
        raise FileNotFoundError(
            f"找不到清洗后数据：{cleaned_path}。请先运行 2.py 或 main.py。"
        )
    return pd.read_csv(cleaned_path, encoding="utf-8-sig")


def run(base_dir=None, df=None):
    """根据清洗后的数据生成两张分布图。"""
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent
    else:
        base_dir = Path(base_dir)
    if df is None:
        df = _load_cleaned_data(base_dir)

    figure_dir = base_dir / "analysis_output" / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # Top5 出版社饼图。扇区百分比以 Top5 合计为分母。
    publisher_data = df.dropna(subset=["出版社编号"])
    top5_publishers = publisher_data["出版社编号"].value_counts().head(5)
    top5_total = int(top5_publishers.sum())
    known_publisher_total = int(publisher_data.shape[0])

    figure, axis = plt.subplots(figsize=(9, 7))
    axis.pie(
        top5_publishers.values,
        labels=top5_publishers.index.tolist(),
        autopct="%1.1f%%",
        startangle=90,
        counterclock=False,
        pctdistance=0.72,
        wedgeprops={"edgecolor": "white", "linewidth": 1.2},
        textprops={"fontsize": 11},
    )
    axis.set_title("图书记录数 Top5 出版社分布", fontsize=15, pad=18)
    axis.axis("equal")
    figure.text(
        0.5,
        0.025,
        f"饼图百分比以 Top5 合计 {top5_total} 条为分母；占已知出版社记录 {top5_total / known_publisher_total:.1%}",
        ha="center",
        fontsize=10,
    )
    figure.tight_layout(rect=[0, 0.06, 1, 1])
    publisher_figure_path = figure_dir / "01_出版社Top5图书数量饼图.png"
    figure.savefig(publisher_figure_path, dpi=200, bbox_inches="tight")
    plt.close(figure)

    # 按 guide.docx 指定的边界重新分箱，确保横轴顺序固定。
    price_bins = [0, 25, 50, 100, 150, 200, 500, np.inf]
    price_labels = [
        "[0,25)",
        "[25,50)",
        "[50,100)",
        "[100,150)",
        "[150,200)",
        "[200,500)",
        "500元以上",
    ]
    price_categories = pd.cut(
        df["价格数值"],
        bins=price_bins,
        labels=price_labels,
        right=False,
    )
    price_distribution = price_categories.value_counts().sort_index()

    figure, axis = plt.subplots(figsize=(11, 6.5))
    colors = [
        "#5B8FF9",
        "#5AD8A6",
        "#5D7092",
        "#F6BD16",
        "#E8684A",
        "#6DC8EC",
        "#9270CA",
    ]
    bars = axis.bar(
        price_distribution.index.astype(str),
        price_distribution.values,
        color=colors,
        width=0.72,
    )
    axis.set_title("图书价格区间分布", fontsize=15, pad=14)
    axis.set_xlabel("价格区间（元）", fontsize=11)
    axis.set_ylabel("图书记录数（条）", fontsize=11)
    axis.tick_params(axis="x", labelrotation=12)
    axis.set_ylim(0, max(price_distribution.values) * 1.15)
    for bar, count in zip(bars, price_distribution.values):
        axis.annotate(
            f"{int(count):,}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )
    figure.tight_layout()
    price_figure_path = figure_dir / "02_图书价格区间分布柱形图.png"
    figure.savefig(price_figure_path, dpi=200, bbox_inches="tight")
    plt.close(figure)

    print("=== 步骤三：分布类图表 ===")
    print(
        f"Top5出版社合计 {top5_total} 条，占出版社信息完整记录 "
        f"{top5_total / known_publisher_total:.1%}。"
    )
    print("各价格区间记录数：")
    print(price_distribution.to_string())
    print(f"出版社饼图：{publisher_figure_path.relative_to(base_dir)}")
    print(f"价格柱形图：{price_figure_path.relative_to(base_dir)}")
    return publisher_figure_path, price_figure_path


if __name__ == "__main__":
    run()
