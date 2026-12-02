#!/usr/bin/env python3
"""Validate/read CoPack's Fig.2(b) single-mount fallback counters.

Example:
  python3 check_fig2b_fallback_stats.py /sys/fs/cf2fs/nvme1n1/fallback_stats

Read only AFTER the benchmark completes writes and syncfs() succeeds.
"""
import argparse
from pathlib import Path

KEYS = (
    'total_clusters',
    'f2fs_not_worth',
    'copack_fallback',
    'rescued_clusters',
    'successful_pairs',
    'extra_raw_clusters',
    'incomplete_raw_attempts',
)


def parse(text):
    values = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 2 or fields[0] not in KEYS or fields[0] in values:
            raise ValueError(f'unexpected/duplicate statistics line: {line!r}')
        values[fields[0]] = int(fields[1])
    if set(values) != set(KEYS):
        raise ValueError(f'missing statistics: {set(KEYS) - set(values)}')
    if any(v < 0 for v in values.values()):
        raise ValueError('negative statistics are invalid')
    return values


def validate(v):
    n = v['total_clusters']
    baseline = v['f2fs_not_worth']
    actual = v['copack_fallback']
    rescued = v['rescued_clusters']
    pairs = v['successful_pairs']
    extra = v['extra_raw_clusters']
    assert n > 0, 'No eligible, finalized clusters were measured'
    assert baseline <= n and actual <= n, 'fallback numerator exceeds denominator'
    assert 2 * pairs <= n, 'a successful pair requires two clusters'
    assert rescued <= 2 * pairs, 'rescued clusters cannot exceed pair clusters'
    assert extra <= actual, 'extra raw clusters are a subset of actual raw clusters'
    assert rescued <= baseline, 'rescued clusters must be natively not worth compressing'
    assert v['incomplete_raw_attempts'] == 0, 'incomplete raw submissions: INVALID RUN'
    assert baseline == actual + rescued - extra, (
        'inconsistent per-cluster counts: expected '
        'f2fs_not_worth == copack_fallback + rescued_clusters - extra_raw_clusters'
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stats', type=Path, help='sysfs stats file or saved snapshot')
    args = p.parse_args()
    v = parse(args.stats.read_text())
    validate(v)
    n = v['total_clusters']
    print('PASS: per-cluster statistics are internally consistent')
    print(f'Clusters observed: {n}')
    print(f'F2FS-Comp equivalent not-worth rate: {100 * v["f2fs_not_worth"] / n:.4f}%')
    print(f'CoPack actual raw fallback rate:   {100 * v["copack_fallback"] / n:.4f}%')
    print(f'Rescued by CoPack: {v["rescued_clusters"]} clusters in {v["successful_pairs"]} pairs')
    if v['extra_raw_clusters']:
        print('WARNING: extra_raw_clusters > 0: not all raw writes were caused by poor compression')


if __name__ == '__main__':
    main()
