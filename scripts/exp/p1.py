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

# Figure size: width = 170 mm
fig_width_mm = 170
fig_height_mm = 54   # reduced from previous version
figsize = (fig_width_mm / 25.4, fig_height_mm / 25.4)

# ==========================================
# 2) Original sizes used for normalization
# ==========================================
original_sizes = {
    "enwik9": 1000005632,
    "fdroid": 1632825344,
    "silesia": 211968000,
    "linux_kernel": 1570525184,
}

# ==========================================
# 3) Compression results: physical_bytes
# ==========================================
results = {
    ("enwik9", "lz4"):  {"CoPack": 625811456,  "F2FS-Comp": 697982976},
    ("enwik9", "lzo"):  {"CoPack": 606420992,  "F2FS-Comp": 694706176},
    ("enwik9", "zstd"): {"CoPack": 465580032,  "F2FS-Comp": 476672000},

    ("fdroid", "lz4"):  {"CoPack": 1432354816, "F2FS-Comp": 1468882944},
    ("fdroid", "lzo"):  {"CoPack": 1428402176, "F2FS-Comp": 1460510720},
    ("fdroid", "zstd"): {"CoPack": 1364115456, "F2FS-Comp": 1390100480},

    ("silesia", "lz4"):  {"CoPack": 124977152, "F2FS-Comp": 136101888},
    ("silesia", "lzo"):  {"CoPack": 122310656, "F2FS-Comp": 132100096},
    ("silesia", "zstd"): {"CoPack": 99500032,  "F2FS-Comp": 108924928},

    ("linux_kernel", "lz4"):  {"CoPack": 882335744, "F2FS-Comp": 901881856},
    ("linux_kernel", "lzo"):  {"CoPack": 869298176, "F2FS-Comp": 887283712},
    ("linux_kernel", "zstd"): {"CoPack": 817950720, "F2FS-Comp": 848146432},
}

# ==========================================
# 4) Order on x-axis: 12 combinations
# ==========================================
order = [
    ("enwik9", "lz4"),
    ("enwik9", "lzo"),
    ("enwik9", "zstd"),
    ("fdroid", "lz4"),
    ("fdroid", "lzo"),
    ("fdroid", "zstd"),
    ("silesia", "lz4"),
    ("silesia", "lzo"),
    ("silesia", "zstd"),
    ("linux_kernel", "lz4"),
    ("linux_kernel", "lzo"),
    ("linux_kernel", "zstd"),
]

# ==========================================
# 5) Normalize data
# ==========================================
x_labels = []
original_vals = []
copack_vals = []
f2fs_vals = []

short_name = {
    "enwik9": "E",
    "fdroid": "F",
    "silesia": "S",
    "linux_kernel": "L",
}

for dataset, algo in order:
    base = original_sizes[dataset]
    x_labels.append(f"{short_name[dataset]}\n{algo}")
    original_vals.append(1.0)
    copack_vals.append(results[(dataset, algo)]["CoPack"] / base)
    f2fs_vals.append(results[(dataset, algo)]["F2FS-Comp"] / base)

# ==========================================
# 6) Colors
# ==========================================
COLOR_ORIGINAL = "#5B9EF8"
COLOR_COPACK   = "#75CA87"
COLOR_F2FS     = "#F0905F"

# ==========================================
# 7) Helper: top-rounded rectangle only
# ==========================================
def add_top_rounded_bar(ax, x_center, height, width, radius, color, zorder=3):
    """
    Draw a bar with square bottom corners and rounded top corners only.
    radius is in data coordinates.
    """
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
# 8) Plot geometry
# ==========================================
cluster_step = 0.88
x = np.arange(len(order)) * cluster_step

bar_w = 0.28
offset = bar_w
corner_radius = 0.010

fig, ax = plt.subplots(figsize=figsize)

# Draw bars
# Order in each cluster: Original, F2FS-Comp, CoPack
add_top_rounded_bars(ax, x - offset, original_vals, bar_w, corner_radius, COLOR_ORIGINAL)
add_top_rounded_bars(ax, x,          f2fs_vals,     bar_w, corner_radius, COLOR_F2FS)
add_top_rounded_bars(ax, x + offset, copack_vals,   bar_w, corner_radius, COLOR_COPACK)

# Axes and labels
ax.set_ylabel("Normalized size (Original = 1)")
ax.set_xticks(x)
ax.set_xticklabels(x_labels, rotation=0, ha="center")

# x limits
left_lim  = x[0] - 0.70
right_lim = x[-1] + 0.70
ax.set_xlim(left_lim, right_lim)

# y range
ymax = max(max(original_vals), max(copack_vals), max(f2fs_vals))
ax.set_ylim(0, ymax * 1.16)

# Grid
ax.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.6)
ax.set_axisbelow(True)

# Optional dataset separators
group_separators = [
    (x[2] + x[3]) / 2,
    (x[5] + x[6]) / 2,
    (x[8] + x[9]) / 2,
]
for pos in group_separators:
    ax.axvline(pos, color="gray", linestyle=":", linewidth=0.5, alpha=0.7)

# Legend: inside top-center
legend_handles = [
    Patch(facecolor=COLOR_ORIGINAL, edgecolor='none', label="Original"),
    Patch(facecolor=COLOR_F2FS,     edgecolor='none', label="F2FS-Comp"),
    Patch(facecolor=COLOR_COPACK,   edgecolor='none', label="CoPack"),
]
ax.legend(
    handles=legend_handles,
    loc="upper center",
    bbox_to_anchor=(0.5, 1.01),
    ncol=3,
    frameon=False,
    columnspacing=1.2,
    handletextpad=0.5,
    borderaxespad=0.2
)

# Spine and ticks
for spine in ax.spines.values():
    spine.set_linewidth(0.6)

ax.tick_params(axis='both', width=0.6, length=3)

# Layout: reduce bottom blank area
fig.subplots_adjust(
    left=0.08,
    right=0.995,
    bottom=0.18,
    top=0.93
)

# Save
fig.savefig("copack_vs_f2fscomp_normalized_bar_final.pdf")
fig.savefig("copack_vs_f2fscomp_normalized_bar_final.png", dpi=600)

plt.close(fig)