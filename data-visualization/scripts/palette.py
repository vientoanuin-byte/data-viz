#!/usr/bin/env python3
"""数据可视化配色工具：生成定性/顺序/发散色板，检查对比度与色觉障碍下的可辨性。

仅依赖标准库。用法：

  python palette.py list
  python palette.py qualitative --n 6 [--scheme okabe-ito]
  python palette.py sequential  --n 7 [--scheme blues]
  python palette.py diverging   --n 9 [--scheme rdbu]
  python palette.py check "#2E74B5" "#D95F02" "#1B9E77"

check 输出每色的 WCAG 对比度，并报告三种色觉障碍模拟下最近色对的 OKLab 色差
（< 0.05 视为模拟后难以区分，经验阈值）。
"""

import argparse
import math
import sys

# ColorBrewer 经典色板；okabe-ito 为色盲安全定性色板；viridis 为感知均匀顺序色板。
QUALITATIVE = {
    "okabe-ito": ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"],
    "set2": ["#66C2A5", "#FC8D62", "#8DA0CB", "#E78AC3", "#A6D854", "#FFD92F", "#E5C494", "#B3B3B3"],
    "dark2": ["#1B9E77", "#D95F02", "#7570B3", "#E7298A", "#66A61E", "#E6AB02", "#A6761D", "#666666"],
    "paired": ["#A6CEE3", "#1F78B4", "#B2DF8A", "#33A02C", "#FB9A99", "#E31A1C",
               "#FDBF6F", "#FF7F00", "#CAB2D6", "#6A3D9A", "#FFFF99", "#B15928"],
    "accent": ["#7FC97F", "#BEAED4", "#FDC086", "#FFFF99", "#386CB0", "#F0027F", "#BF5B17", "#666666"],
}
SEQUENTIAL = {
    "blues": ["#DEEBF7", "#C6DBEF", "#9ECAE1", "#6BAED6", "#4292C6", "#2171B5", "#08519C", "#084594"],
    "greens": ["#E5F5E0", "#C7E9C0", "#A1D99B", "#74C476", "#41AB5D", "#238B45", "#006D2C", "#00441B"],
    "orrd": ["#FFF7EC", "#FEE8C8", "#FDD49E", "#FDBB84", "#FC8D59", "#EF6548", "#D7301F", "#990000"],
    "ylgnbu": ["#FFFFD9", "#EDF8B1", "#C7E9B4", "#7FCDBB", "#41B6C4", "#1D91C0", "#225EA8", "#0C2C84"],
    "viridis": ["#440154", "#472D7B", "#3B528B", "#2C728E", "#21908D", "#27AD81", "#5DC863", "#AADC32", "#FDE725"],
}
DIVERGING = {
    "rdbu": ["#67001F", "#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#F7F7F7",
             "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC", "#053061"],
    "brbg": ["#543005", "#8C510A", "#BF812D", "#DFC27D", "#F6E8C3", "#F5F5F5",
             "#C7EAE5", "#80CDC1", "#35978F", "#01665E", "#003C30"],
    "piyg": ["#8E0152", "#C51B7D", "#DE77AE", "#F1B6DA", "#FDE0EF", "#F7F7F7",
             "#E6F5D0", "#B8E186", "#7FBC41", "#4D9221", "#276419"],
    "rdylbu": ["#A50026", "#D73027", "#F46D43", "#FDAE61", "#FEE090", "#FFFFBF",
               "#E0F3F8", "#ABD9E9", "#74ADD1", "#4575B4", "#313695"],
}

# Machado et al. 2009, severity 1.0, 作用于线性 RGB。
CVD = {
    "protanopia": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deuteranopia": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritanopia": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}
DELTA_E_WARN = 0.05


def parse_hex(text):
    t = text.strip().lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    if len(t) != 6:
        raise ValueError(f"无法解析颜色: {text}")
    try:
        return [int(t[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    except ValueError:
        raise ValueError(f"无法解析颜色: {text}")


def to_hex(rgb):
    return "#" + "".join(f"{round(max(0.0, min(1.0, c)) * 255):02X}" for c in rgb)


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_srgb(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def luminance(rgb):
    r, g, b = (to_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(rgb1, rgb2):
    a, b = luminance(rgb1), luminance(rgb2)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def to_oklab(rgb):
    r, g, b = (to_linear(c) for c in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return [
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    ]


def from_oklab(lab):
    L, a, b = lab
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return [
        to_srgb(4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_),
        to_srgb(-1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_),
        to_srgb(-0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_),
    ]


def simulate(rgb, kind):
    lin = [to_linear(c) for c in rgb]
    m = CVD[kind]
    return [to_srgb(sum(m[i][j] * lin[j] for j in range(3))) for i in range(3)]


def delta_e(lab1, lab2):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(lab1, lab2)))


def ramp(anchors, n):
    """在 OKLab 中沿锚点等参数插值，保留两端。n 等于锚点数时原样返回。"""
    hexes = anchors if n == len(anchors) else None
    if hexes:
        return [parse_hex(h) for h in hexes]
    labs = [to_oklab(parse_hex(h)) for h in anchors]
    out = []
    for i in range(n):
        t = i / (n - 1) if n > 1 else 0.0
        pos = t * (len(labs) - 1)
        lo = min(int(pos), len(labs) - 2)
        f = pos - lo
        out.append(from_oklab([labs[lo][k] * (1 - f) + labs[lo + 1][k] * f for k in range(3)]))
    return out


def worst_pair(colors, kind):
    sims = [to_oklab(simulate(c, kind)) for c in colors]
    worst, pair = None, None
    for i in range(len(sims)):
        for j in range(i + 1, len(sims)):
            d = delta_e(sims[i], sims[j])
            if worst is None or d < worst:
                worst, pair = d, (i, j)
    return worst, pair


def report(colors, label):
    hexes = [to_hex(c) for c in colors]
    print(f"{label}: {', '.join(hexes)}")
    if len(colors) < 2:
        return
    for kind in CVD:
        d, pair = worst_pair(colors, kind)
        if d is None:
            continue
        flag = "  <-- 难以区分" if d < DELTA_E_WARN else ""
        print(f"  {kind:13s} 最小色差 {d:.3f}  ({hexes[pair[0]]} vs {hexes[pair[1]]}){flag}")


def cmd_generate(args, table, kind_label, default):
    scheme = args.scheme or default
    if scheme not in table:
        raise ValueError(f"未知方案 '{scheme}'，可用: {', '.join(table)}")
    if args.n < 1:
        raise ValueError("--n 必须是不小于 1 的整数")
    anchors = table[scheme]

    if kind_label == "定性":
        colors = [parse_hex(h) for h in anchors[:args.n]]
        if args.n > len(anchors):
            print(f"警告: {scheme} 只有 {len(anchors)} 个可辨类别色，已输出前 {len(colors)} 个；"
                  f"类别更多时合并为“其他”（中性灰）或改用形状、纹理、直接标注。")
    else:
        colors = ramp(anchors, args.n)
        if kind_label == "发散" and args.n % 2 == 0:
            print("提示: 偶数级发散色阶没有中性中点，需要明确的基准色时用奇数级。")
        if kind_label == "顺序" and args.n >= 6:
            print("提示: 亮度层次达到 6 个及以上时读者难以逐级分辨（建议少于 6 个）；"
                  "作为连续色标配图例读取时可忽略。")

    report(colors, f"{kind_label} {scheme} n={len(colors)}")
    if kind_label == "顺序" and len(colors) > 1:
        lum = [luminance(c) for c in colors]
        mono = all(lum[i] >= lum[i + 1] for i in range(len(lum) - 1)) or \
            all(lum[i] <= lum[i + 1] for i in range(len(lum) - 1))
        print(f"  亮度单调: {'是' if mono else '否（顺序色阶应单调）'}")


def cmd_check(args):
    colors = [parse_hex(c) for c in args.colors]
    white, black = [1.0, 1.0, 1.0], [0.0, 0.0, 0.0]
    print(f"{'颜色':9s} {'对白':>6s} {'对黑':>6s}  模拟后(protan/deutan/tritan)")
    for c in colors:
        sims = " ".join(to_hex(simulate(c, k)) for k in CVD)
        print(f"{to_hex(c):9s} {contrast(c, white):6.2f} {contrast(c, black):6.2f}  {sims}")
    report(colors, "整体")


def cmd_list(_):
    for name, table in (("定性", QUALITATIVE), ("顺序", SEQUENTIAL), ("发散", DIVERGING)):
        print(f"\n{name}:")
        for scheme, anchors in table.items():
            print(f"  {scheme:10s} {len(anchors):2d} 级  {', '.join(anchors)}")


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description="图表配色生成与检查")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="列出内置色板")
    for cmd, helptext in (("qualitative", "定性/分类色板"), ("sequential", "顺序色阶"), ("diverging", "发散色阶")):
        sp = sub.add_parser(cmd, help=helptext)
        sp.add_argument("--n", type=int, default=6)
        sp.add_argument("--scheme")
    cp = sub.add_parser("check", help="检查对比度与色觉障碍可辨性")
    cp.add_argument("colors", nargs="+")
    args = p.parse_args()

    try:
        if args.cmd == "list":
            cmd_list(args)
        elif args.cmd == "check":
            cmd_check(args)
        elif args.cmd == "qualitative":
            cmd_generate(args, QUALITATIVE, "定性", "okabe-ito")
        elif args.cmd == "sequential":
            cmd_generate(args, SEQUENTIAL, "顺序", "blues")
        else:
            cmd_generate(args, DIVERGING, "发散", "rdbu")
    except ValueError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
