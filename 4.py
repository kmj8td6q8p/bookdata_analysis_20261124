# -*- coding: utf-8 -*-
"""步骤四：绘制评论相关性热力图和年度出版数据三维散点图。"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from pyecharts import options as opts
from pyecharts.charts import Scatter3D


COMMENT_COLUMNS = [
    "总评论数/条",
    "长评数/条",
    "好评数/条",
    "中评数/条",
    "差评数/条",
    "图片评论数/条",
]


def _load_cleaned_data(base_dir):
    cleaned_path = base_dir / "analysis_output" / "线上书籍数据_清洗后.csv"
    if not cleaned_path.exists():
        raise FileNotFoundError(
            f"找不到清洗后数据：{cleaned_path}。请先运行 2.py 或 main.py。"
        )
    return pd.read_csv(cleaned_path, encoding="utf-8-sig")


def run(base_dir=None, df=None):
    """根据清洗后的数据生成评论关系图及最近十年年度图。"""
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent
    else:
        base_dir = Path(base_dir)
    if df is None:
        df = _load_cleaned_data(base_dir)

    figure_dir = base_dir / "analysis_output" / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # 六类评论数的 Pearson 相关系数矩阵与热力图。
    comment_corr = df[COMMENT_COLUMNS].corr()
    lower_triangle = comment_corr.where(
        np.tril(np.ones(comment_corr.shape), k=-1).astype(bool)
    )
    correlation_pairs = lower_triangle.stack().sort_values()
    lowest_pair = correlation_pairs.index[0]
    lowest_correlation = float(correlation_pairs.iloc[0])
    highest_pair = correlation_pairs.index[-1]
    highest_correlation = float(correlation_pairs.iloc[-1])

    figure, axis = plt.subplots(figsize=(10, 8))
    sns.heatmap(
        comment_corr,
        annot=True,
        fmt=".2f",
        cmap="RdYlBu_r",
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.5,
        cbar_kws={"label": "Pearson 相关系数"},
        ax=axis,
    )
    axis.set_title("图书评论数量相关性热力图", fontsize=15, pad=14)
    axis.tick_params(axis="x", labelrotation=25)
    axis.tick_params(axis="y", labelrotation=0)
    figure.tight_layout()
    correlation_figure_path = figure_dir / "03_评论数量相关性热力图.png"
    figure.savefig(correlation_figure_path, dpi=200, bbox_inches="tight")
    plt.close(figure)

    # 按年份聚合书籍记录数和评分均值，并选取最近十个有数据的年份。
    dated_data = df.dropna(subset=["年份"]).copy()
    annual_summary = dated_data.groupby("年份").agg(
        书籍数量=("书籍编号", "count"),
        平均评分=("书籍评分/分", "mean"),
        零分数量=("书籍评分/分", lambda values: int(values.eq(0).sum())),
    )
    recent_10_years = annual_summary.tail(10).copy()
    if recent_10_years.empty:
        raise ValueError("没有可用于年度聚合的有效出版日期。")

    recent_year_min = int(recent_10_years.index.min())
    recent_year_max = int(recent_10_years.index.max())
    annual_scatter_data = [
        [int(year), round(float(row["平均评分"]), 2), int(row["书籍数量"])]
        for year, row in recent_10_years.iterrows()
    ]

    # Pyecharts 交互式三维散点图。
    scatter_3d = (
        Scatter3D(
            init_opts=opts.InitOpts(
                width="1100px",
                height="760px",
                page_title="近10年出版数量与评分三维散点图",
            )
        )
        .add(
            series_name="年度出版数据",
            data=annual_scatter_data,
            xaxis3d_opts=opts.Axis3DOpts(
                name="出版年份",
                type_="value",
                min_=recent_year_min,
                max_=recent_year_max,
            ),
            yaxis3d_opts=opts.Axis3DOpts(
                name="平均评分（分）",
                type_="value",
                min_=0,
                max_=100,
            ),
            zaxis3d_opts=opts.Axis3DOpts(
                name="书籍数量（条）",
                type_="value",
                min_=0,
            ),
            grid3d_opts=opts.Grid3DOpts(width=100, height=100, depth=100),
            itemstyle_opts=opts.ItemStyleOpts(opacity=0.85),
            label_opts=opts.LabelOpts(is_show=False),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(
                title="近10年出版数量与评分三维散点图",
                subtitle=(
                    f"出版年份 {recent_year_min}—{recent_year_max}；"
                    "年度评分均值包含0分记录，解读时需留意评分数据口径"
                ),
            ),
            visualmap_opts=opts.VisualMapOpts(
                min_=int(recent_10_years["书籍数量"].min()),
                max_=int(recent_10_years["书籍数量"].max()),
                dimension=2,
                is_calculable=True,
            ),
        )
    )
    scatter_3d_path = figure_dir / "04_近10年出版数量与评分三维散点图.html"
    scatter_3d.render(str(scatter_3d_path))

    # 生成静态预览图，便于直接查看或插入报告。
    figure = plt.figure(figsize=(10, 7.5))
    axis_3d = figure.add_subplot(111, projection="3d")
    scatter_points = axis_3d.scatter(
        recent_10_years.index.astype(int),
        recent_10_years["平均评分"],
        recent_10_years["书籍数量"],
        c=recent_10_years["书籍数量"],
        cmap="viridis",
        s=75,
        alpha=0.9,
        edgecolors="white",
        linewidths=0.6,
    )
    axis_3d.set_title("近10年出版数量与评分三维散点图", pad=18)
    axis_3d.set_xlabel("出版年份", labelpad=10)
    axis_3d.set_ylabel("平均评分（分）", labelpad=10)
    axis_3d.set_zlabel("书籍记录数（条）", labelpad=10)
    axis_3d.set_zlim(bottom=0)
    figure.colorbar(
        scatter_points,
        ax=axis_3d,
        pad=0.12,
        shrink=0.7,
        label="书籍记录数（条）",
    )
    figure.text(
        0.5,
        0.02,
        "评分均值包含原始0分记录；0分可能代表未评分，年度质量比较需结合评分覆盖率。",
        ha="center",
        fontsize=9,
    )
    figure.tight_layout(rect=[0, 0.05, 1, 1])
    scatter_3d_png_path = figure_dir / "04_近10年出版数量与评分三维散点图_静态.png"
    figure.savefig(scatter_3d_png_path, dpi=200, bbox_inches="tight")
    plt.close(figure)

    print("=== 步骤四：评论关系与年度趋势图 ===")
    print(
        f"相关性最高：{highest_pair[0]} / {highest_pair[1]} = {highest_correlation:.4f}；"
        f"最低：{lowest_pair[0]} / {lowest_pair[1]} = {lowest_correlation:.4f}"
    )
    print(f"年度图范围：{recent_year_min}—{recent_year_max}")
    print(f"评论热力图：{correlation_figure_path.relative_to(base_dir)}")
    print(f"三维静态图：{scatter_3d_png_path.relative_to(base_dir)}")
    print(f"三维交互图：{scatter_3d_path.relative_to(base_dir)}")
    return correlation_figure_path, scatter_3d_png_path, scatter_3d_path


if __name__ == "__main__":
    run()
