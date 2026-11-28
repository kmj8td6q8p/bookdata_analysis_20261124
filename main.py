# -*- coding: utf-8 -*-
"""线上网站书籍数据分析项目的顺序入口。"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


def load_step(filename):
    """按文件路径加载数字命名的步骤脚本（如 1.py）。"""
    step_path = BASE_DIR / filename
    spec = spec_from_file_location("step_" + filename.replace(".", "_"), step_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载步骤脚本：{step_path}")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    print("开始执行线上网站书籍数据分析项目。")

    # （一）读取数据并进行质量探查
    raw_data = load_step("1.py").run(BASE_DIR)

    # （二）处理缺失值，转换价格和日期，生成派生字段
    cleaned_data = load_step("2.py").run(BASE_DIR, raw_data)

    # （三）绘制出版社与价格分布图
    load_step("3.py").run(BASE_DIR, cleaned_data)

    # （四）绘制评论相关性与年度三维散点图
    load_step("4.py").run(BASE_DIR, cleaned_data)

    print("分析流程完成。分析报告由单独文件提供，不在此入口中生成。")


if __name__ == "__main__":
    main()
