#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
from svgpathtools import svg2paths, Line, QuadraticBezier, CubicBezier


def flip_y(coord, height):
    """将 SVG 的 Y 坐标（向下为正）翻转为数学坐标系（向上为正）"""
    # return height - coord
    return coord


def format_float(x, precision=6):
    """格式化浮点数，避免科学计数法，保留必要精度"""
    s = f"{x:.{precision}f}"
    # 移除尾部多余零和小数点
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    if s == "" or s == "-":
        s = "0"
    return s


def generate_parametric_expressions(
    input_svg="./data/luluka_banana_skeleton.svg", output_file="parametric_out.txt"
):
    if not os.path.exists(input_svg):
        print(f"❌ 错误: 找不到文件 {input_svg}")
        return

    try:
        paths, attributes = svg2paths(input_svg)
    except Exception as e:
        print(f"❌ 无法解析 SVG 文件: {e}")
        return

    # 尝试从第一个 <svg> 标签获取 viewBox 高度
    height = 1000.0
    if attributes and len(attributes) > 0:
        attr = attributes[0]
        if "viewBox" in attr:
            try:
                vb = attr["viewBox"].split()
                if len(vb) == 4:
                    height = float(vb[3])
            except ValueError, IndexError:
                pass
        elif "height" in attr:
            try:
                h_str = attr["height"]
                if h_str.endswith("px"):
                    h_str = h_str[:-2]
                height = float(h_str)
            except ValueError:
                pass

    print(f"ℹ️ 使用画布高度: {height}")

    with open(output_file, "w", encoding="utf-8") as f:
        # f.write("# SVG 转参数方程\n")
        # f.write("# 适用于 Desmos（需开启参数绘图）\n")
        # f.write("# 每段曲线独立，t ∈ [0, 1]\n")
        # f.write("-" * 50 + "\n\n")

        segment_index = 0
        for i, path in enumerate(paths):
            for j, segment in enumerate(path):
                # 提取原始点（复数）
                if isinstance(segment, Line):
                    start = segment.start
                    end = segment.end

                    x0 = start.real
                    y0 = flip_y(start.imag, height)
                    x1 = end.real
                    y1 = flip_y(end.imag, height)

                    # f.write(f"# Path {i}, Segment {j}: Line\n")
                    f.write(
                        f"({format_float(x0)} + t*({format_float(x1 - x0)}), "
                    )
                    f.write(
                        f"{format_float(y0)} + t*({format_float(y1 - y0)}))"
                    )
                    f.write("\\{0 < t < 1\\}\n")

                elif isinstance(segment, QuadraticBezier):
                    start = segment.start
                    ctrl = segment.control
                    end = segment.end

                    x0 = start.real
                    y0 = flip_y(start.imag, height)
                    x1 = ctrl.real
                    y1 = flip_y(ctrl.imag, height)
                    x2 = end.real
                    y2 = flip_y(end.imag, height)

                    # f.write(f"# Path {i}, Segment {j}: Quadratic Bezier\n")
                    f.write(
                        f"(({format_float(x0)})*(1-t)^2 + 2*({format_float(x1)})*(1-t)*t + ({format_float(x2)})*t^2, "
                    )
                    f.write(
                        f"({format_float(y0)})*(1-t)^2 + 2*({format_float(y1)})*(1-t)*t + ({format_float(y2)})*t^2)"
                    )
                    f.write("\\{0<t<1\\}\n")

                elif isinstance(segment, CubicBezier):
                    start = segment.start
                    ctrl1 = segment.control1
                    ctrl2 = segment.control2
                    end = segment.end

                    x0 = start.real
                    y0 = flip_y(start.imag, height)
                    x1 = ctrl1.real
                    y1 = flip_y(ctrl1.imag, height)
                    x2 = ctrl2.real
                    y2 = flip_y(ctrl2.imag, height)
                    x3 = end.real
                    y3 = flip_y(end.imag, height)

                    # f.write(f"# Path {i}, Segment {j}: Cubic Bezier\n")
                    f.write(
                        # f"x_{segment_index}(t) = ({format_float(x0)})*(1-t)^3 + "
                        f"(({format_float(x0)})*(1-t)^3 + "
                        f"3*({format_float(x1)})*(1-t)^2*t + "
                        f"3*({format_float(x2)})*(1-t)*t^2 + "
                        f"({format_float(x3)})*t^3, "
                    )
                    f.write(
                        f"({format_float(y0)})*(1-t)^3 + "
                        f"3*({format_float(y1)})*(1-t)^2*t + "
                        f"3*({format_float(y2)})*(1-t)*t^2 + "
                        f"({format_float(y3)})*t^3)"
                    )
                    f.write(" \\{0 < t < 1\\}\n")

                else:
                    # 忽略 Arc、Close 等其他类型
                    continue

                segment_index += 1

    print(f"✅ 转换完成！共导出 {segment_index} 段参数曲线。")
    print(f"📄 结果已保存至: {os.path.abspath(output_file)}")
    print("\n💡 使用提示：")
    # print("  1. 打开 https://www.desmos.com/calculator")
    # print("  2. 输入例如：(x_0(t), y_0(t)) {0 ≤ t ≤ 1}")
    # print("  3. 逐段添加，或批量粘贴（Desmos 支持多行）")
    # 配合以下 JS 食用
    # const currentState = Calc.getState();
    # const newState = JSON.parse(JSON.stringify(currentState));
    # newState.expressions.list = newState.expressions.list.map(item => {
    #     if (item.type === 'expression' && item.id && !item.error) {
    #         return { ...item, color: '#000000' };
    #     }
    #     return item;
    # });
    # Calc.setState(newState);


if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_svg = sys.argv[1]
    else:
        input_svg = "./data/luluka_banana_skeleton.svg"

    output_file = "parametric_desmos.txt"
    generate_parametric_expressions(input_svg, output_file)


