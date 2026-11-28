# -*- coding: utf-8 -*-
"""步骤一：读取 CSV，查看数据结构、缺失值和重复记录。"""

from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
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


def run(base_dir=None):
    """读取原始数据、打印并保存质量探查结果，返回原始 DataFrame。"""
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent
    else:
        base_dir = Path(base_dir)

    data_path = base_dir / "线上网站书籍数据.csv"
    output_dir = base_dir / "analysis_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    if not data_path.exists():
        raise FileNotFoundError(f"找不到数据文件：{data_path}")

    # 数据文件为 GBK 编码，需显式指定 encoding。
    df = pd.read_csv(data_path, encoding="gbk")
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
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

    print("=== 步骤一：数据读取与质量探查 ===")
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

    summary_path = output_dir / "数据质量探查摘要.txt"
    summary = "\n".join(
        [
            "线上网站书籍数据质量探查摘要",
            f"数据文件：{data_path.name}，编码：GBK",
            f"原始数据规模：{df.shape[0]} 行 × {df.shape[1]} 列",
            "",
            "字段类型：",
            df.dtypes.to_string(),
            "",
            "前5行：",
            df.head().to_string(index=False),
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
        ]
    )
    summary_path.write_text(summary, encoding="utf-8-sig")
    print(f"探查摘要已保存：{summary_path.relative_to(base_dir)}")
    return df


if __name__ == "__main__":
    run()
