#!/usr/bin/env python3
"""Aggregate exactly five independent CoPack/F2FS Fig. 3 performance runs.

Usage:
    python3 summarize_fig3_five_runs.py run1.csv run2.csv run3.csv run4.csv run5.csv \
        --output fig3_lz4_means.csv

Each CSV must be the batch runner's fig2_results.csv, containing one row per
(system, dataset, algorithm, workers, mode). The script refuses missing/duplicate
keys, mismatched workloads, malformed or non-finite performance observations.
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import statistics
import sys
import math

KEYS = ('system','dataset','algorithm','workers','mode')
METRICS = ('throughput_MiB_s','IOPS','device_read_bytes','device_read_requests',
           'device_write_bytes','device_write_requests','processed_bytes','operations')


def read_run(path):
    rows = {}
    with path.open(newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        missing = (set(KEYS)|set(METRICS)) - set(r.fieldnames or [])
        if missing:
            raise ValueError(f'{path}: missing columns {sorted(missing)}')
        for idx, row in enumerate(r, 2):
            key = tuple(row[x] for x in KEYS)
            if key in rows:
                raise ValueError(f'{path}:{idx}: duplicate key {key}')
            if row['mode'] not in ('write','seqread','randread'):
                raise ValueError(f'{path}:{idx}: bad mode {row["mode"]}')
            vals = {}
            for m in METRICS:
                try:
                    x = float(row[m])
                except (TypeError, ValueError) as e:
                    raise ValueError(f'{path}:{idx}: invalid {m}={row[m]}') from e
                if not math.isfinite(x) or x < 0:
                    raise ValueError(f'{path}:{idx}: invalid {m}={x}')
                vals[m] = x
            if vals['processed_bytes'] <= 0:
                raise ValueError(f'{path}:{idx}: empty run')
            if row['mode'] != 'write' and vals['device_read_bytes'] <= 0:
                raise ValueError(f'{path}:{idx}: cold read produced zero device reads')
            rows[key] = vals
    if not rows:
        raise ValueError(f'{path}: empty CSV')
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('run_csvs', nargs=5, type=Path, help='five different independent run CSV paths')
    ap.add_argument('--output', required=True, type=Path)
    args = ap.parse_args()
    paths = [p.resolve() for p in args.run_csvs]
    if len(set(paths)) != 5:
        ap.error('Specify five distinct CSV file paths, one per independent run')
    all_runs = [read_run(p) for p in paths]
    expected = set(all_runs[0])
    for n, run in enumerate(all_runs[1:], 2):
        if set(run) != expected:
            missing = sorted(expected-set(run))[:5]
            extra = sorted(set(run)-expected)[:5]
            raise ValueError(f'Run {n} has different configuration keys; missing={missing}, extra={extra}')
        for key in expected:
            if run[key]['processed_bytes'] != all_runs[0][key]['processed_bytes']:
                raise ValueError(f'Run {n}, {key}: inconsistent processed_bytes')
    fieldnames = list(KEYS) + ['run_count', 'mean_throughput_MiB_s', 'sd_throughput_MiB_s',
                               'mean_IOPS', 'sd_IOPS', 'mean_device_read_bytes',
                               'mean_device_read_requests', 'mean_device_write_bytes',
                               'mean_device_write_requests', 'processed_bytes']
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for key in sorted(expected):
            vv = [run[key] for run in all_runs]
            rec = dict(zip(KEYS, key))
            rec['run_count'] = 5
            for metric in ('throughput_MiB_s', 'IOPS'):
                vals = [x[metric] for x in vv]
                rec['mean_'+metric] = f'{statistics.mean(vals):.6f}'
                rec['sd_'+metric] = f'{statistics.stdev(vals):.6f}'
            for metric in ('device_read_bytes','device_read_requests',
                           'device_write_bytes','device_write_requests'):
                rec['mean_'+metric] = f'{statistics.mean(x[metric] for x in vv):.3f}'
            rec['processed_bytes'] = f'{vv[0]["processed_bytes"]:.0f}'
            w.writerow(rec)
    print(f'PASS: {len(expected)} configurations × 5 independent CSVs; saved {args.output}')
    print('For Fig. 3: use mean_throughput_MiB_s for write/seqread and mean_IOPS for randread.')
    print('The historical plot_fig2a_lz4_mean_165mm_v5.py embeds numbers; update DATA manually.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as e:
        print('ERROR:', e, file=sys.stderr)
        sys.exit(1)
