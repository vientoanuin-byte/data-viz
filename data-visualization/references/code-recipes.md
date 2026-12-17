# 代码骨架

用于快速产出符合规范的图。先定任务与数据类型再选图，不要从"会调用哪个函数"反推图表。

## 0. 通用规则

- 显式设置尺寸、坐标轴标签、单位、范围、颜色与图例，不要依赖默认值。
- 多个子图共享合理尺度、保持间距与对齐；比较对象用一致编码。
- 注释只强调关键结论；填色表达范围、置信区间或组成，不做纯装饰。
- 类别无自然顺序时先排序再画；柱状图 y 轴从 0 开始。
- 配色用 `scripts/palette.py` 生成，不要随手写死颜色。

## 1. 库选择

| 库 | 定位 | 适合 |
|---|---|---|
| Matplotlib | 基础静态绘图 | 可重复的静态统计图、论文与报告 |
| Seaborn | Matplotlib 上层统计可视化 | 分布、分类比较、回归、矩阵 |
| Pandas `.plot` | DataFrame 自带 | 快速探索，与清洗流程衔接 |
| Plotly | 交互式图形库 | 悬停、缩放、筛选、网页或 Notebook |
| Pyecharts | ECharts 的 Python 封装 | 网页交互图表、树图、地图 |
| D3.js | 高度定制的 Web 可视化 | 定制布局与交互，无现成模板 |

## 2. Matplotlib

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(x, y, color="#2E74B5", marker="o", label="指标")
ax.fill_between(x, lower, upper, color="#2E74B5", alpha=0.15)   # 置信区间
ax.annotate("关键变化", xy=(x0, y0), xytext=(x1, y1), arrowprops={"arrowstyle": "->"})
ax.set(xlabel="时间", ylabel="数值", title="趋势与区间")
ax.legend(loc="best")
fig.tight_layout()
```

排序柱状图 + 直接标注（替代图例）：

```python
d = df.sort_values("value")
fig, ax = plt.subplots(figsize=(7, 0.35 * len(d) + 1.2))
ax.barh(d["name"], d["value"], color="#2E74B5")
ax.set_xlim(0, d["value"].max() * 1.15)          # 零基线
for y, v in enumerate(d["value"]):
    ax.text(v, y, f" {v:,.0f}", va="center")      # 直接标注
ax.set_xlabel("指标（单位）")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
```

分布与关系：

```python
fig, axes = plt.subplots(1, 3, figsize=(15, 4))
axes[0].hist(x, bins=30, color="#2E74B5", edgecolor="white")     # 分箱宽度会改变观感
axes[1].boxplot([g1, g2, g3], labels=["A", "B", "C"])            # 多组分布
axes[2].scatter(x, y, s=18, alpha=0.35, color="#2E74B5")         # 重叠用透明度
axes[2].axhline(y.mean(), ls="--", c="gray", lw=1)               # 参考线
fig.tight_layout()
```

子图共享尺度：

```python
fig, axes = plt.subplots(2, 3, figsize=(15, 7), sharex=True, sharey=True)
for ax, (name, g) in zip(axes.ravel(), df.groupby("group")):
    ax.plot(g["t"], g["v"], color="#2E74B5")
    ax.set_title(name)
fig.supxlabel("时间"); fig.supylabel("数值")
fig.tight_layout()
```

常用接口速查：`plt.scatter(x, y, s, c, alpha, marker)`、`plt.plot(color, linestyle, linewidth, marker, label)`、`plt.hist(bins, density, alpha, edgecolor)`、`plt.bar/barh`、`plt.subplots(nrows, ncols, figsize, sharex, sharey)`、`xlim/ylim`、`xscale/yscale`、`legend`、`text/annotate`、`fill_between`。

## 3. Seaborn

```python
import seaborn as sns

sns.histplot(data=df, x="value", hue="group", element="step", stat="density")
sns.boxplot(data=df, x="group", y="value")
sns.heatmap(df.corr(numeric_only=True), cmap="RdBu_r", center=0, annot=True)
sns.pairplot(df, hue="group", corner=True)
```

## 4. Plotly（交互）

```python
import plotly.express as px

fig = px.scatter(df, x="x", y="y", color="group", hover_data=["name", "date"],
                 color_discrete_sequence=["#0072B2", "#E69F00", "#009E73"])
fig.update_traces(marker=dict(size=8, opacity=0.6))
fig.update_layout(xaxis_title="X（单位）", yaxis_title="Y（单位）", legend_title_text="")
fig.show()
```

## 5. Pyecharts（地图/树图）

```python
from pyecharts.charts import Map, TreeMap
from pyecharts import options as opts

Map().add("指标", data_pair, "china").set_global_opts(
    visualmap_opts=opts.VisualMapOpts(min_=0, max_=100, range_color=["#DEEBF7", "#08519C"])
).render("map.html")
```

## 6. D3.js（v7）

五步：建 SVG 画布 → 定义数据与比例尺 → 定义坐标轴 → 加图形与文字 → 加坐标轴。

```html
<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>
<script>
d3.csv("data.csv").then(raw => {
  const data = raw.map(d => ({ name: d.name, value: +d.value }));   // CSV 值默认是字符串，必须转换
  const W = 700, H = 420, M = { t: 20, r: 20, b: 40, l: 50 };
  const svg = d3.select("body").append("svg").attr("width", W).attr("height", H);

  const x = d3.scaleBand().domain(data.map(d => d.name))
             .range([M.l, W - M.r]).padding(0.15);
  const y = d3.scaleLinear().domain([0, d3.max(data, d => d.value)])
             .nice().range([H - M.b, M.t]);        // SVG 的 y 轴向下为正，range 要倒着写

  svg.selectAll("rect").data(data).join("rect")
     .attr("x", d => x(d.name)).attr("y", d => y(d.value))
     .attr("width", x.bandwidth()).attr("height", d => H - M.b - y(d.value))
     .attr("fill", "#2E74B5");

  svg.append("g").attr("transform", `translate(0,${H - M.b})`).call(d3.axisBottom(x));
  svg.append("g").attr("transform", `translate(${M.l},0)`).call(d3.axisLeft(y));
});
</script>
```

必须知道的：
- `d3.csv()` 返回的对象字段值全是字符串，用 `+d.value` 或 `d3.autoType` 转换。
- `select()` 取第一个，`selectAll()` 取全部，链式调用；class 用 `.`，id 用 `#`。
- `datum()` 绑定一个数据，`data()` 把数组逐项绑定到选择集；回调 `function(d, i)`，i 从 0 开始。
- 比例尺 = domain（定义域，数据）→ range（值域，像素），返回函数；离散类别用 `scaleBand`/`scaleOrdinal`。
- 坐标轴用 `axisTop/Right/Bottom/Left`，通过 `call()` 应用到选择集。
- 动画用 `transition().duration().delay().ease()`。

悬停 tooltip：把下面这段放进上面 `then` 回调内部、定义完 `svg` 之后（`svg` 与 `data` 都在那个作用域里）；提示框的 div 放在 body 中。

```html
<div id="tip" style="position:absolute; pointer-events:none; opacity:0; background:#fff;
     border:1px solid #ccc; padding:4px 8px; font:12px sans-serif;"></div>
<script>
const tip = d3.select("#tip");
const fmt = d3.format(",");                          // 数值格式化，避免 1234.0000001

svg.selectAll("rect")
   .on("mouseenter", function (event, d) {
     d3.select(this).attr("fill", "#08519C");        // 悬停即反馈
     tip.style("opacity", 1)
        .html(`<b>${d.name}</b><br>${fmt(d.value)}`)
        .style("left", event.pageX + 12 + "px")      // 用 pageX/pageY，页面滚动后仍对齐
        .style("top", event.pageY - 28 + "px");
   })
   .on("mousemove", (event) => tip.style("left", event.pageX + 12 + "px")
                                     .style("top", event.pageY - 28 + "px"))
   .on("mouseleave", function () {
     d3.select(this).attr("fill", "#2E74B5");
     tip.style("opacity", 0);
   });
</script>
```

要点：`pointer-events:none` 防止 tooltip 挡住鼠标造成闪烁；数值用 `d3.format` 而不是直接拼；悬停时改颜色本身就是"操作必须有反馈"的最小实现。

工程上必知：
- 数据连接三态 enter/update/exit，v6+ 用 `selection.join()`；只更新变化部分，不要全删重建。
- 模块分工：`d3-selection`（选择与 `on()` 事件）、`d3-scale`、`d3-axis`、`d3-shape`（line/area/arc/pie 生成器）、`d3-array`（extent/max/sum/group/rollup）、`d3-hierarchy`（hierarchy + tree/treemap/pack）、`d3-force`（forceSimulation）、`d3-transition`、`d3-zoom`/`d3-brush`/`d3-drag`。
- 交互三件套：tooltip = `mousemove`/`mouseout` + 绝对定位 div；刷选 = `d3.brush()` + 过滤数据；联动高亮 = 共享一份 selected 状态，各视图按状态改 opacity/stroke。
- 元素上万个时 SVG DOM 会卡，改 Canvas + 手动命中测试，D3 仍可用于比例尺与布局计算。
- 缩放后要重绘坐标轴；绘制逻辑放在数据加载回调里。

## 7. 配色接入

```bash
python scripts/palette.py qualitative --n 5 --scheme okabe-ito
python scripts/palette.py sequential --n 7 --scheme blues
python scripts/palette.py check "#0072B2" "#E69F00" "#009E73"
```

把输出的 hex 直接写进代码的 `color=` / `cmap=` / `color_discrete_sequence=`。
