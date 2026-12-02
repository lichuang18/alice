import matplotlib
matplotlib.use("Agg")   # server/no-GUI environment

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Patch

# =========================
# 1) Global style settings
# =========================
plt.rcParams.update({
    "font.family": "Times New Roman",
    "font.size": 7,
    "axes.labelsize": 7,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# Figure size: width = 88 mm
fig_width_mm = 88
fig_height_mm = 50
figsize = (fig_width_mm / 25.4, fig_height_mm / 25.4)

# ==========================================
# 2) Raw physical_bytes data
# ==========================================
data = {
    "enwik9": {
        "lz4":  {"CoPack": 625811456,  "F2FS-Comp": 697982976},
        "lzo":  {"CoPack": 606420992,  "F2FS-Comp": 694706176},
        "zstd": {"CoPack": 465580032,  "F2FS-Comp": 476672000},
    },
    "fdroid": {
        "lz4":  {"CoPack": 1432354816, "F2FS-Comp": 1468882944},
        "lzo":  {"CoPack": 1428402176, "F2FS-Comp": 1460510720},
        "zstd": {"CoPack": 1364115456, "F2FS-Comp": 1390100480},
    },
    "silesia": {
        "lz4":  {"CoPack": 124977152, "F2FS-Comp": 136101888},
        "lzo":  {"CoPack": 122310656, "F2FS-Comp": 132100096},
        "zstd": {"CoPack": 99500032,  "F2FS-Comp": 108924928},
    },
    "linux_kernel": {
        "lz4":  {"CoPack": 882335744, "F2FS-Comp": 901881856},
        "lzo":  {"CoPack": 869298176, "F2FS-Comp": 887283712},
        "zstd": {"CoPack": 817950720, "F2FS-Comp": 848146432},
    },
}

# ==========================================
# 3) Compute extra space saving rate (%)
#    relative to F2FS-Comp
# ==========================================
def saving_rate(copack, f2fs):
    return (f2fs - copack) / f2fs * 100.0

datasets = ["enwik9", "fdroid", "silesia", "linux_kernel"]
dataset_labels = ["enwik9", "fdroid", "silesia", "linux_kernel"]

lz4_vals = []
lzo_vals = []
zstd_vals = []

for ds in datasets:
    lz4_vals.append(saving_rate(data[ds]["lz4"]["CoPack"], data[ds]["lz4"]["F2FS-Comp"]))
    lzo_vals.append(saving_rate(data[ds]["lzo"]["CoPack"], data[ds]["lzo"]["F2FS-Comp"]))
    zstd_vals.append(saving_rate(data[ds]["zstd"]["CoPack"], data[ds]["zstd"]["F2FS-Comp"]))

# ==========================================
# 4) Colors
# ==========================================
COLOR_LZ4  = "#5B9EF8"
COLOR_LZO  = "#75CA87"
COLOR_ZSTD = "#F0905F"

# ==========================================
# 5) Helper: top-rounded bar
# ==========================================
def add_top_rounded_bar(ax, x_center, height, width, radius, color, zorder=3):
    x0 = x_center - width / 2.0
    x1 = x_center + width / 2.0
    y0 = 0.0
    y1 = height

    r = min(radius, width / 2.0, height)

    verts = [
        (x0, y0),              # bottom-left
        (x0, y1 - r),          # left side up

        (x0, y1 - r),          # start curve (top-left)
        (x0, y1),              # control
        (x0 + r, y1),          # end curve

        (x1 - r, y1),          # top edge

        (x1 - r, y1),          # start curve (top-right)
        (x1, y1),              # control
        (x1, y1 - r),          # end curve

        (x1, y0),              # right side down
        (x0, y0),              # close
    ]

    codes = [
        Path.MOVETO,
        Path.LINETO,

        Path.CURVE3,
        Path.CURVE3,
        Path.LINETO,

        Path.LINETO,

        Path.CURVE3,
        Path.CURVE3,
        Path.LINETO,

        Path.LINETO,
        Path.CLOSEPOLY,
    ]

    path = Path(verts, codes)
    patch = PathPatch(path, facecolor=color, edgecolor="none", zorder=zorder)
    ax.add_patch(patch)

def add_top_rounded_bars(ax, x_positions, heights, width, radius, color, zorder=3):
    for x, h in zip(x_positions, heights):
        add_top_rounded_bar(ax, x, h, width, radius, color, zorder=zorder)

# ==========================================
# 6) Plot geometry
#    narrower figure => make spacing tighter
# ==========================================
cluster_step = 0.92   # smaller gap between dataset groups
x = np.arange(len(datasets)) * cluster_step

bar_w = 0.24          # increase bar width to be visually closer to previous figure
offset = 0.24         # nearly adjacent bars within a group
corner_radius = 0.10

fig, ax = plt.subplots(figsize=figsize)

# Draw bars: lz4, lzo, zstd
add_top_rounded_bars(ax, x - offset, lz4_vals,  bar_w, corner_radius, COLOR_LZ4)
add_top_rounded_bars(ax, x,          lzo_vals,  bar_w, corner_radius, COLOR_LZO)
add_top_rounded_bars(ax, x + offset, zstd_vals, bar_w, corner_radius, COLOR_ZSTD)

# Axes and labels
ax.set_ylabel("Extra space saving rate (%)")
ax.set_xticks(x)
ax.set_xticklabels(dataset_labels, rotation=0, ha="center")

# x limits: tighten margins
ax.set_xlim(x[0] - 0.42, x[-1] + 0.42)

# y limits
ymax = max(max(lz4_vals), max(lzo_vals), max(zstd_vals))
ax.set_ylim(0, ymax * 1.22)

# Grid
ax.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.6)
ax.set_axisbelow(True)

# Legend
legend_handles = [
    Patch(facecolor=COLOR_LZ4,  edgecolor='none', label="lz4"),
    Patch(facecolor=COLOR_LZO,  edgecolor='none', label="lzo"),
    Patch(facecolor=COLOR_ZSTD, edgecolor='none', label="zstd"),
]
ax.legend(
    handles=legend_handles,
    loc="upper center",
    bbox_to_anchor=(0.5, 1.01),
    ncol=3,
    frameon=False,
    columnspacing=1.0,
    handletextpad=0.5,
    borderaxespad=0.2
)

# Optional: annotate values above bars
def annotate(ax, x_positions, values, dy=0.15):
    for xi, yi in zip(x_positions, values):
        ax.text(xi, yi + dy, f"{yi:.1f}", ha="center", va="bottom", fontsize=6.5)

# annotate(ax, x - offset, lz4_vals)
# annotate(ax, x,          lzo_vals)
# annotate(ax, x + offset, zstd_vals)

# Spines and ticks
for spine in ax.spines.values():
    spine.set_linewidth(0.6)

ax.tick_params(axis='both', width=0.6, length=3)

# Layout
fig.subplots_adjust(
    left=0.11,
    right=0.995,
    bottom=0.12,
    top=0.93
)

# Save
fig.savefig("copack_extra_space_saving_rate_vs_f2fscomp_88mm.pdf")
fig.savefig("copack_extra_space_saving_rate_vs_f2fscomp_88mm.png", dpi=600)

plt.close(fig)