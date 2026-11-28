# -*- coding: utf-8 -*-
"""线上网站书籍数据可视化分析课程项目。

按 guide.docx 的步骤依次完成数据探查、清洗转换与图表绘制。分析报告已单独提供，不由本脚本生成。
运行：在项目 venv 中执行 python main.py。
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from pyecharts import options as opts
from pyecharts.charts import Scatter3D


def main():
    # 项目路径与结果目录
    base_dir = Path(__file__).resolve().parent
    data_path = base_dir / "线上网站书籍数据.csv"
    output_dir = base_dir / "analysis_output"
    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(f"找不到数据文件：{data_path}")

    # （一）数据读取与质量探查
    # guide.docx 指定该 CSV 为 GBK 编码，因此显式指定编码。
    df = pd.read_csv(data_path, encoding="gbk")
    original_rows, original_columns = df.shape
    required_columns = [
        "书籍编号",
        "出版社编号",
        "出版时间",
        "价格/元",
        "类型",
        "总评论数/条",
        "长评数/条",
        "好评数/条",
        "中评数/条",
        "差评数/条",
        "图片评论数/条",
        "评论平均得分/分",
        "书籍评分/分",
    ]
    missing_columns = [column for column in required_columns if column not in df.columns]
    if missing_columns:
        raise ValueError(f"CSV 缺少项目所需字段：{missing_columns}")

    missing_summary = pd.DataFrame(
        {
            "缺失数量": df.isnull().sum(),
            "缺失比例(%)": (df.isnull().mean() * 100).round(2),
        }
    )
    full_duplicate_count = int(df.duplicated().sum())
    duplicate_id_excess_count = int(df.duplicated(subset=["书籍编号"]).sum())
    duplicate_id_rows = df[df.duplicated(subset=["书籍编号"], keep=False)]
    duplicate_id_group_sizes = duplicate_id_rows.groupby("书籍编号").size()
    duplicate_id_group_count = int(duplicate_id_group_sizes.size)
    duplicate_id_member_count = int(duplicate_id_rows.shape[0])
    duplicate_id_exact_rows = int(duplicate_id_rows.duplicated().sum())
    unique_id_count = int(df["书籍编号"].nunique(dropna=True))

    print("=== （一）数据读取与质量探查 ===")
    print(f"数据文件：{data_path.name}（encoding='gbk'）")
    print(f"数据规模：{df.shape[0]} 行 × {df.shape[1]} 列")
    print("前5行：")
    print(df.head().to_string(index=False))
    print("\n字段类型：")
    print(df.dtypes.to_string())
    print("\n逐列缺失值：")
    print(missing_summary.to_string())
    print(f"\n完全重复行：{full_duplicate_count}")
    print(
        f"书籍编号重复的多余行：{duplicate_id_excess_count}；"
        f"重复编号组：{duplicate_id_group_count}；"
        f"涉及记录：{duplicate_id_member_count}；"
        f"唯一编号数：{unique_id_count}"
    )

    # （二）缺失值处理与格式转换
    # 出版社、日期无法从其他字段可靠推断，不做填充；在需要相应字段的分析中
    # 按分析任务排除缺失记录。价格与评论字段保持完整，因此这些分析仍使用全量记录。
    publisher_missing_count = int(df["出版社编号"].isna().sum())
    date_missing_count = int(df["出版时间"].isna().sum())
    missing_publisher_and_date = int(
        (df["出版社编号"].isna() & df["出版时间"].isna()).sum()
    )
    missing_either_count = int(
        df[["出版社编号", "出版时间"]].isna().any(axis=1).sum()
    )
    publisher_data = df.dropna(subset=["出版社编号"]).copy()

    # 价格字段含人民币符号和千分位分隔符，移除非数字及小数点字符后转为浮点数。
    price_text = (
        df["价格/元"]
        .astype("string")
        .str.replace(r"[^0-9.]", "", regex=True)
    )
    price_numeric = pd.to_numeric(price_text, errors="coerce")
    price_conversion_failures = int(
        (df["价格/元"].notna() & price_numeric.isna()).sum()
    )
    df["价格数值"] = price_numeric.astype(float)

    # 统一日期分隔符，清理前导空格与斜线，再解析为 datetime。
    date_text = (
        df["出版时间"]
        .astype("string")
        .str.replace("/", "-", regex=False)
        .str.lstrip(" -/")
    )
    df["出版日期"] = pd.to_datetime(date_text, errors="coerce")
    date_conversion_failures = int(
        (df["出版时间"].notna() & df["出版日期"].isna()).sum()
    )
    valid_date_rows = int(df["出版日期"].notna().sum())

    # 按要求生成价格区间与出版年份。right=False 表示左闭右开。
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
    df["价格区间"] = pd.cut(
        df["价格数值"],
        bins=price_bins,
        labels=price_labels,
        right=False,
    )
    df["年份"] = df["出版日期"].dt.year

    price_out_of_bins = int(df["价格区间"].isna().sum())
    price_conversion_failures += price_out_of_bins
    print("\n=== （二）缺失值处理与格式转换 ===")
    print(
        f"原始记录 {original_rows} 行；出版社缺失 {publisher_missing_count} 行，"
        f"按出版社分析后 {publisher_data.shape[0]} 行。"
    )
    print(
        f"出版时间缺失 {date_missing_count} 行，日期转换失败（非空原值）"
        f"{date_conversion_failures} 行；日期有效记录 {valid_date_rows} 行。"
    )
    print(
        f"出版社与出版时间同时缺失 {missing_publisher_and_date} 行；"
        f"至少一项缺失 {missing_either_count} 行；"
        f"若做完整案例筛选将剩 {original_rows - missing_either_count} 行。"
    )
    print(f"价格转换或价格分箱异常：{price_conversion_failures} 行。")
    print("缺失值不作推测性填充；绘图时仅排除对应字段缺失的记录。")

    # Matplotlib / Seaborn 中文与负号设置
    sns.set_theme(style="whitegrid")
    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # （三）分布类图表：Top5 出版社图书数量饼图
    top5_publishers = publisher_data["出版社编号"].value_counts().head(5)
    top5_total = int(top5_publishers.sum())
    known_publisher_total = int(publisher_data.shape[0])
    top_publisher_name = str(top5_publishers.index[0])
    top_publisher_count = int(top5_publishers.iloc[0])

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

    # （三）分布类图表：指定价格区间柱形图
    price_distribution = df["价格区间"].value_counts().sort_index()
    figure, axis = plt.subplots(figsize=(11, 6.5))
    bars = axis.bar(
        price_distribution.index.astype(str),
        price_distribution.values,
        color=["#5B8FF9", "#5AD8A6", "#5D7092", "#F6BD16", "#E8684A", "#6DC8EC", "#9270CA"],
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

    # （四）关系类图表：六类评论数量相关性热力图
    comment_columns = [
        "总评论数/条",
        "长评数/条",
        "好评数/条",
        "中评数/条",
        "差评数/条",
        "图片评论数/条",
    ]
    comment_corr = df[comment_columns].corr()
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

    # （四）关系类图表：按年聚合并取最近10个出版年度，生成 Pyecharts 三维散点图。
    # 书籍数量按数据记录行计数；评分均值按 guide.docx 的口径保留原始0分。
    dated_data = df.dropna(subset=["年份"]).copy()
    annual_summary = dated_data.groupby("年份").agg(
        书籍数量=("书籍编号", "count"),
        平均评分=("书籍评分/分", "mean"),
        零分数量=("书籍评分/分", lambda values: int(values.eq(0).sum())),
        非零评分均值=(
            "书籍评分/分",
            lambda values: float(values[values.gt(0)].mean())
            if values.gt(0).any()
            else np.nan,
        ),
    )
    recent_10_years = annual_summary.tail(10).copy()
    if recent_10_years.empty:
        raise ValueError("没有可用于年度聚合的有效出版日期。")

    recent_year_min = int(recent_10_years.index.min())
    recent_year_max = int(recent_10_years.index.max())
    annual_scatter_data = [
        [
            int(year),
            round(float(row["平均评分"]), 2),
            int(row["书籍数量"]),
        ]
        for year, row in recent_10_years.iterrows()
    ]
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
                    f"出版年份 {recent_year_min}—{recent_year_max}；评分均值含0分，"
                    "年度评分均值含0分记录，解读时需留意评分数据口径"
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

    # 额外输出同一组年度数据的静态三维图，方便离线预览。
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

    # 输出清洗后的数据，保留原始字段并附加价格数值、出版日期、价格区间和年份。
    cleaned_data_path = output_dir / "线上书籍数据_清洗后.csv"
    df.to_csv(cleaned_data_path, index=False, encoding="utf-8-sig")

    # 输出便于复核的探查摘要。
    quality_summary_path = output_dir / "数据质量探查摘要.txt"
    quality_summary = "\n".join(
        [
            "线上网站书籍数据质量探查摘要",
            f"数据文件：{data_path.name}，编码：GBK",
            f"原始数据规模：{original_rows} 行 × {original_columns} 列",
            "",
            "字段类型：",
            df[required_columns].dtypes.to_string(),
            "",
            "前5行：",
            df[required_columns].head().to_string(index=False),
            "",
            "缺失值统计：",
            missing_summary.to_string(),
            "",
            f"完全重复行：{full_duplicate_count}",
            f"书籍编号唯一值：{unique_id_count}",
            f"重复编号组：{duplicate_id_group_count}",
            f"重复编号涉及记录：{duplicate_id_member_count}",
            f"重复编号多余行（keep='first'口径）：{duplicate_id_excess_count}",
            f"重复编号记录中的完全重复行：{duplicate_id_exact_rows}",
            "",
            f"价格转换失败：{price_conversion_failures} 行",
            f"出版时间原始缺失：{date_missing_count} 行",
            f"非空出版时间解析失败：{date_conversion_failures} 行",
            f"有效出版日期：{valid_date_rows} 行",
            f"出版社分析记录：{publisher_data.shape[0]} 行",
            f"出版年份分析记录：{dated_data.shape[0]} 行",
        ]
    )
    quality_summary_path.write_text(quality_summary, encoding="utf-8-sig")

    price_counts = price_distribution.astype(int)
    price_total = int(price_counts.sum())
    below_50_count = int(price_counts.iloc[0] + price_counts.iloc[1])
    below_50_share = below_50_count / price_total if price_total else 0
    price_median = float(df["价格数值"].median())

    print("\n=== （三）与（四）图表结果 ===")
    print(f"Top5出版社合计：{top5_total} 条，最大出版社：{top_publisher_name}（{top_publisher_count} 条）")
    print(f"价格中位数：{price_median:.2f} 元；低于50元：{below_50_count} 条（{below_50_share:.1%}）")
    print(
        f"评论相关性最高：{highest_pair[0]} / {highest_pair[1]} = {highest_correlation:.4f}；"
        f"最低：{lowest_pair[0]} / {lowest_pair[1]} = {lowest_correlation:.4f}"
    )
    print(f"三维散点图年份：{recent_year_min}—{recent_year_max}")
    print("\n=== 输出文件 ===")
    print(f"清洗后数据：{cleaned_data_path.relative_to(base_dir)}")
    print(f"质量摘要：{quality_summary_path.relative_to(base_dir)}")
    print(f"图表目录：{figure_dir.relative_to(base_dir)}")
    print("项目处理完成。")


if __name__ == "__main__":
    main()
