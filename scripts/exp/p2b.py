#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fig. 2(b): fallback rate, four datasets, two compression schemes.

Standalone plot script; no external CSV needed.
Outputs PDF (fixed size, without tight), SVG, and 1200-dpi PNG next to script.
"""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ALGOS = ['LZ4', 'LZO', 'ZSTD']
# Input measurements are percentages (not permille).
DATA = {
    'enwik9': {
        'F2FS-Comp': [0.000000, 0.013107, 0.000000],
        'CoPack': [0.000000, 0.001638, 0.000000],
    },
    'linux_kernel': {
        'F2FS-Comp': [0.016584, 0.015077, 0.007538],
        'CoPack': [0.012061, 0.012061, 0.006031],
    },
    'silesia': {
        'F2FS-Comp': [12.033099, 12.528033, 9.914160],
        'CoPack': [10.208027, 10.780295, 4.384812],
    },
    'fdroid': {
        'F2FS-Comp': [73.240511, 73.441280, 67.421223],
        'CoPack': [67.797665, 69.239186, 65.367357],
    },
}
PANEL_ORDER = ['enwik9', 'linux_kernel', 'silesia', 'fdroid']
PANEL_TITLE = {
    'enwik9': 'enwik9',
    'linux_kernel': 'Linux kernel',
    'silesia': 'Silesia',
    'fdroid': 'F-Droid',
}
Y_CFG = {
    'enwik9': {'permille': True, 'ylim': (0, 0.16), 'yticks': [0, .04, .08, .12, .16]},
    'linux_kernel': {'permille': True, 'ylim': (0, 0.20), 'yticks': [0, .05, .10, .15, .20]},
    # v3: increase Silesia from 15 to 20 to avoid legend/curve collision
    'silesia': {'permille': False, 'ylim': (0, 20), 'yticks': [0, 5, 10, 15, 20]},
    'fdroid': {'permille': False, 'ylim': (0, 100), 'yticks': [0, 25, 50, 75, 100]},
}
COLORS = {'F2FS-Comp': '#D4B45B', 'CoPack': '#82B876'}

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'Tinos', 'Liberation Serif', 'DejaVu Serif'],
    'font.size': 7,
    'axes.titlesize': 7,
    'axes.labelsize': 7,
    'xtick.labelsize': 7,
    'ytick.labelsize': 7,
    'legend.fontsize': 6,
    'pdf.fonttype': 42,
    'ps.fonttype': 42,
    'svg.fonttype': 'none',
    'axes.linewidth': .7,
})

WIDTH_MM = 88.0
HEIGHT_MM = WIDTH_MM * .78


def make_figure():
    fig, axes = plt.subplots(
        2, 2,
        figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4),
        dpi=300,
    )
    axes = axes.ravel()
    x = np.arange(len(ALGOS))
    line_style = {'linewidth': 1.0, 'markersize': 3.8}

    handles = [
        Line2D([0], [0], color=COLORS['F2FS-Comp'], marker='o',
               markerfacecolor='white', markeredgecolor=COLORS['F2FS-Comp'],
               markeredgewidth=.9, linewidth=1, markersize=3.8, label='F2FS-Comp'),
        Line2D([0], [0], color=COLORS['CoPack'], marker='o',
               markerfacecolor=COLORS['CoPack'], markeredgecolor=COLORS['CoPack'],
               markeredgewidth=.8, linewidth=1, markersize=3.8, label='CoPack'),
    ]

    for ax, name in zip(axes, PANEL_ORDER):
        cfg = Y_CFG[name]
        multiplier = 10.0 if cfg['permille'] else 1.0  # percent -> permille
        for system in ('F2FS-Comp', 'CoPack'):
            values = np.array(DATA[name][system]) * multiplier
            ax.plot(
                x, values, color=COLORS[system], marker='o',
                markerfacecolor='white' if system == 'F2FS-Comp' else COLORS[system],
                markeredgecolor=COLORS[system],
                markeredgewidth=.9 if system == 'F2FS-Comp' else .8,
                **line_style,
            )

        ax.set_title(PANEL_TITLE[name], pad=1.5)
        ax.set_xlim(-.2, len(ALGOS)-.8)
        ax.set_xticks(x, ALGOS)
        ax.set_ylim(*cfg['ylim'])
        ax.set_yticks(cfg['yticks'])
        ax.grid(axis='y', linestyle='--', linewidth=.45, alpha=.45)
        ax.tick_params(direction='out', length=2.2, width=.7, pad=1.2)
        for spine in ax.spines.values():
            spine.set_linewidth(.7)

        # v3: light grey legend frame, not a black line.
        legend = ax.legend(
            handles=handles, loc='upper right', ncol=1,
            frameon=True, facecolor='white', framealpha=.94,
            edgecolor='#DADADA', fontsize=6,
            borderpad=.20, handlelength=1.3,
            handletextpad=.4, labelspacing=.20, borderaxespad=.30,
        )
        legend.get_frame().set_linewidth(.45)

    axes[0].set_ylabel('Fallback Rate (‰)', labelpad=2)
    axes[2].set_ylabel('Fallback Rate (%)', labelpad=2)

    # No bottom-row 'Algorithm' labels.
    for ax in axes:
        ax.set_xlabel('')

    # Fixed canvas, manual layout. Do not call tight_layout or use bbox_inches='tight'.
    fig.subplots_adjust(
        left=.118, right=.973, bottom=.08, top=.95,
        wspace=.23, hspace=.30,
    )
    return fig


def main():
    fig = make_figure()
    base = Path(__file__).resolve().parent / 'fig2b_fallback_88mm_v3'
    fig.savefig(base.with_suffix('.pdf'))  # no tight
    fig.savefig(base.with_suffix('.png'), dpi=1200)  # 1200-dpi PNG
    fig.savefig(base.with_suffix('.svg'))
    plt.close(fig)
    for suffix in ('.pdf', '.png', '.svg'):
        print(base.with_suffix(suffix))


if __name__ == '__main__':
    main()
