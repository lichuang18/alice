#!/usr/bin/env python3
"""Inspect 4-page cluster upper bound, matching alice(2).zip compress.c.
Usage: python3 check_fig2b_source_cluster_bound.py /path/to/dataset
This does not touch the destination disk and requires no root privileges.
"""
import os
import stat
import sys
from pathlib import Path


def regular_file_sizes(path):
    if path.is_file():
        yield path.stat().st_size
    else:
        for root, _, names in os.walk(path):
            for name in names:
                p = Path(root) / name
                s = p.lstat()
                if stat.S_ISREG(s.st_mode):
                    yield s.st_size


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: check_fig2b_source_cluster_bound.py DATASET_PATH')
    target = Path(sys.argv[1])
    if not target.exists():
        raise SystemExit(f'Missing path: {target}')
    files = 0
    bytes_total = 0
    complete_byte_clusters = 0
    partial_four_page_clusters = 0
    for size in regular_file_sizes(target):
        files += 1
        bytes_total += size
        complete_byte_clusters += size // 16384
        partial_four_page_clusters += int(size % 16384 > 3 * 4096)
    max_candidates = complete_byte_clusters + partial_four_page_clusters
    print(f'files                       {files}')
    print(f'logical_bytes               {bytes_total}')
    print(f'whole_16KiB_clusters        {complete_byte_clusters}')
    print(f'tail_four_page_clusters     {partial_four_page_clusters}')
    print(f'page_full_cluster_upper     {max_candidates}')
    print('note: this is an upper bound; other compression-eligibility conditions still apply.')


if __name__ == '__main__':
    main()
