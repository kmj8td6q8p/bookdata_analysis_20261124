# -*- coding: utf-8 -*-
"""步骤二：处理缺失值，转换价格与出版日期，并生成派生字段。"""

from pathlib import Path

import numpy as np
import pandas as pd


def run(base_dir=None, df=None):
    """清洗数据、保存结果并返回清洗后的 DataFrame。

    单独运行本文件时会自行读取原始 CSV；由 main.py 调用时可接收步骤一的数据。
    """
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent
    else:
        base_dir = Path(base_dir)

    data_path = base_dir / "线上网站书籍数据.csv"
    output_dir = base_dir / "analysis_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    if df is None:
        if not data_path.exists():
            raise FileNotFoundError(f"找不到数据文件：{data_path}")
        df = pd.read_csv(data_path, encoding="gbk")
    else:
        df = df.copy()

    original_rows = int(df.shape[0])
    publisher_missing_count = int(df["出版社编号"].isna().sum())
    date_missing_count = int(df["出版时间"].isna().sum())
    missing_both_count = int(
        (df["出版社编号"].isna() & df["出版时间"].isna()).sum()
    )
    missing_either_count = int(
        df[["出版社编号", "出版时间"]].isna().any(axis=1).sum()
    )

    # 出版社与日期无法从其他字段可靠推断；保留原始行，在相应分析中排除缺失值。
    # 价格字段中的货币符号和千分位分隔符通过正则表达式去除，再转为浮点数。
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

    # 日期统一斜线分隔符并去除前导空格、斜线后解析。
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

    # 价格区间按左闭右开分箱；年份从转换后的出版日期提取。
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

    price_bin_failures = int(df["价格区间"].isna().sum())
    price_conversion_failures += price_bin_failures
    publisher_rows = int(df["出版社编号"].notna().sum())
    date_rows = int(df["出版日期"].notna().sum())
    cleaned_path = output_dir / "线上书籍数据_清洗后.csv"
    df.to_csv(cleaned_path, index=False, encoding="utf-8-sig")

    summary_path = output_dir / "数据清洗摘要.txt"
    summary = "\n".join(
        [
            "线上网站书籍数据清洗与转换摘要",
            f"原始记录：{original_rows} 行",
            f"出版社缺失：{publisher_missing_count} 行；出版社分析可用：{publisher_rows} 行",
            f"出版时间缺失：{date_missing_count} 行；有效日期：{date_rows} 行",
            f"出版社与日期同时缺失：{missing_both_count} 行；至少一项缺失：{missing_either_count} 行",
            f"价格转换或分箱异常：{price_conversion_failures} 行",
            f"非空出版时间解析失败：{date_conversion_failures} 行",
            "缺失的出版社、出版时间不作推测性填充；分析时按所需字段排除对应记录。",
            f"清洗后数据：{cleaned_path.name}",
        ]
    )
    summary_path.write_text(summary, encoding="utf-8-sig")

    print("=== 步骤二：缺失值处理与格式转换 ===")
    print(
        f"原始记录 {original_rows} 行；出版社缺失 {publisher_missing_count} 行，"
        f"按出版社分析后 {publisher_rows} 行。"
    )
    print(
        f"出版时间缺失 {date_missing_count} 行；非空日期解析失败 "
        f"{date_conversion_failures} 行；有效日期 {date_rows} 行。"
    )
    print(
        f"出版社与日期同时缺失 {missing_both_count} 行；至少一项缺失 "
        f"{missing_either_count} 行。"
    )
    print(f"价格转换或分箱异常：{price_conversion_failures} 行。")
    print(f"清洗后数据已保存：{cleaned_path.relative_to(base_dir)}")
    print(f"清洗摘要已保存：{summary_path.relative_to(base_dir)}")
    return df


if __name__ == "__main__":
    run()
