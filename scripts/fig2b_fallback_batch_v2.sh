#!/usr/bin/env bash
# Fig.2(b): 12 fresh CoPack writes => 24 comparison values
# (F2FS-Comp-equivalent compression-worth vs CoPack actual raw fallback).
# Requires the patched alice(2).zip cf2fs.ko exposing fallback_stats.
# v2: bound counts full FOUR-PAGE clusters, including a partial last page.
# DESTRUCTIVE: mkfs.f2fs -f /dev/nvme1n1 once for EACH dataset/codec.
set -Eeuo pipefail

ROOT="${ROOT:-/home/lch/work/compress/alice}"
DEV=/dev/nvme1n1                  # Intentionally fixed: dedicated experiment disk.
MNT="$ROOT/test_mount"
RESULT_ROOT="${RESULT_ROOT:-/home/lch/work/compress/fig2_results}"
STATS="/sys/fs/cf2fs/$(basename "$DEV")/fallback_stats"
DATASETS="${DATASETS:-enwik9 fdroid silesia linux_kernel}"
ALGOS="${ALGOS:-lz4 lzo zstd}"
THREADS=1                      # Fig.2(b) is a classification test, not a scaling test.
MOUNT_OPTS_BASE='mode=lfs,background_gc=off,nodiscard,compress_log_size=2,compress_mode=fs,compress_extension=*,compress_cache'

usage() {
    cat <<'EOF'
Usage:
  bash fig2b_fallback_batch.sh --plan
  sudo bash fig2b_fallback_batch.sh
  sudo env DATASETS='enwik9' ALGOS='lz4' bash fig2b_fallback_batch.sh

Default: 4 datasets x 3 codecs = 12 CoPack write experiments, yielding
24 paper results (12 F2FS-Comp-equivalent + 12 CoPack observed).
Each experiment REFORMATS /dev/nvme1n1. Data is IRREVERSIBLY erased.
After one interactive ERASE confirmation, the entire batch runs unattended.
To disable the prompt explicitly: AUTO_CONFIRM=1 (dangerous; opt-in).

Options:
  --plan    Show experiment order; never format or mount anything.
  --help    Display this message.
EOF
}

source_path() {
    case "$1" in
        enwik9)        printf '%s\n' '/home/lch/work/compress/data/enwik9_raw/enwik9' ;;
        fdroid)        printf '%s\n' '/home/lch/work/compress/data/fdriod/fdroid_raw' ;;
        silesia)       printf '%s\n' '/home/lch/work/compress/data/silesia/silesia_raw' ;;
        linux_kernel)  printf '%s\n' '/home/lch/work/compress/data/linux_kernel/linux_kernel_raw' ;;
        *) echo "[ERROR] Unknown dataset: $1" >&2; return 2 ;;
    esac
}

die() { echo "[ERROR] $*" >&2; exit 1; }

PLAN=0
case "${1:-}" in
    '')  (( $# == 0 )) || { usage; exit 2; } ;;
    --plan) (( $# == 1 )) || { usage; exit 2; }; PLAN=1 ;;
    --help|-h) usage; exit 0 ;;
    *) usage; exit 2 ;;
esac
read -r -a DLIST <<< "$DATASETS"
read -r -a ALIST <<< "$ALGOS"
(( ${#DLIST[@]} > 0 && ${#ALIST[@]} > 0 )) || die 'Empty datasets or algorithms'
for d in "${DLIST[@]}"; do source_path "$d" >/dev/null || exit 2; done
for a in "${ALIST[@]}"; do
    case "$a" in lz4|lzo|zstd) ;; *) die "Unknown codec: $a" ;; esac
done
TOTAL=$(( ${#DLIST[@]} * ${#ALIST[@]} ))
echo "[PLAN] $TOTAL CoPack write runs, each produces two Fallback rates ($((2*TOTAL)) results)."
echo "[PLAN] $TOTAL mkfs operations on $DEV; one worker; cluster=16KiB."
i=0
for d in "${DLIST[@]}"; do
    for a in "${ALIST[@]}"; do
        i=$((i+1))
        printf '  %02d/%02d   dataset=%-14s algo=%s\n' "$i" "$TOTAL" "$d" "$a"
    done
done
(( PLAN == 0 )) || exit 0

[[ "$EUID" == 0 ]] || die 'Run as root for mkfs/mount'
[[ -b "$DEV" ]] || die "Not a block device: $DEV"
[[ -d /dev/shm ]] && mountpoint -q /dev/shm || die '/dev/shm must be mounted'
[[ "$(findmnt -n -o FSTYPE -M /dev/shm)" == tmpfs ]] || die '/dev/shm must be a tmpfs mount'
command -v mkfs.f2fs >/dev/null || die 'mkfs.f2fs missing'
for cmd in gcc python3 mount umount findmnt lsblk lsmod modprobe insmod sync cp awk tee mktemp rm; do
    command -v "$cmd" >/dev/null || die "Required command not found: $cmd"
done
[[ -f "$ROOT/cf2fs.ko" ]] || die "Missing compiled module: $ROOT/cf2fs.ko"
if [[ -f "$ROOT/scripts/fig2_realdata_bench.c" ]]; then
    C_SOURCE="$ROOT/scripts/fig2_realdata_bench.c"
elif [[ -f "$ROOT/fig2_realdata_bench.c" ]]; then
    C_SOURCE="$ROOT/fig2_realdata_bench.c"
else
    die "Missing fig2_realdata_bench.c under $ROOT/{scripts/,}"
fi
for d in "${DLIST[@]}"; do
    src="$(source_path "$d")"
    [[ -e "$src" ]] || die "Missing dataset: $src"
done

# Refuse all mounts on this physical device except the exact planned test mount.
# In particular, never accidentally format a disk containing a mounted partition.
while read -r disk_path disk_mount; do
    [[ -n "${disk_mount:-}" ]] || continue
    if [[ "$disk_path" != "$DEV" || "$disk_mount" != "$MNT" ]]; then
        die "Device/partition already mounted: $disk_path at $disk_mount"
    fi
done < <(lsblk -nrpo NAME,MOUNTPOINT "$DEV")
# Other f2fs mounts can conflict with cf2fs module registration and unloading.
while read -r other_mount; do
    [[ -z "$other_mount" || "$other_mount" == "$MNT" ]] || \
        die "Another F2FS/cf2fs mount is active: $other_mount"
done < <(findmnt -rn -t f2fs,cf2fs -o TARGET)

if [[ "${AUTO_CONFIRM:-0}" != 1 ]]; then
    [[ -t 0 ]] || die 'No interactive stdin. Set AUTO_CONFIRM=1 only after verifying DEVICE and --plan.'
    echo
    echo "DANGER: ALL DATA ON $DEV WILL BE LOST ($TOTAL FORMATS)."
    echo "Existing mount $MNT (if present) will be unmounted AFTER confirmation."
    read -r -p "Type exactly 'ERASE $DEV' to continue: " answer
    [[ "$answer" == "ERASE $DEV" ]] || die 'Cancelled; nothing formatted'
else
    echo "[DANGER] AUTO_CONFIRM=1: will format $DEV $TOTAL times."
fi

mkdir -p "$MNT" "$RESULT_ROOT"
OUT="$RESULT_ROOT/fig2b_fallback_$(date +%Y%m%d_%H%M%S)_$$"
mkdir -m 0755 "$OUT"
BIN="$OUT/fig2_realdata_bench"
CSV="$OUT/fig2b_fallback_wide.csv"
LONG_CSV="$OUT/fig2b_fallback_plot.csv"
STAGE=''
MOUNTED=0

# Preserve outputs even if a run fails. Never start the next format after an
# invalid counter snapshot or a failed benchmark/syncfs/umount.
cleanup() {
    local rc=$?
    trap - EXIT
    set +e
    if (( MOUNTED )) && mountpoint -q "$MNT"; then
        sync -f "$MNT" || echo '[WARN] Cleanup sync failed' >&2
        umount "$MNT" || echo "[WARN] Could not unmount $MNT" >&2
    fi
    if [[ -n "$STAGE" && -d "$STAGE" ]]; then
        rm -rf -- "$STAGE" || echo "[WARN] Could not remove RAM stage: $STAGE" >&2
    fi
    if (( rc == 0 )); then
        echo "[DONE] $TOTAL CoPack experiments completed. Results in $OUT"
    else
        echo "[STOPPED] Exit code $rc; inspect partial results in $OUT" >&2
    fi
    exit "$rc"
}
trap cleanup EXIT

# No in-kernel changes or module recompilation: the user already installed the
# counter patch. Compile ONLY the unchanged existing userspace write generator.
echo "[BUILD] gcc -> $BIN"
gcc -O2 -Wall -Wextra -pthread "$C_SOURCE" -o "$BIN"

# The current test mount is permitted and will be replaced only after user consent.
if mountpoint -q "$MNT"; then
    current_source="$(findmnt -n -o SOURCE -M "$MNT")"
    current_type="$(findmnt -n -o FSTYPE -M "$MNT")"
    [[ "$current_source" == "$DEV" ]] || die "Refuse to unmount unrelated source $current_source at $MNT"
    [[ "$current_type" == cf2fs || "$current_type" == f2fs ]] || die "Unexpected existing mount type $current_type"
    echo "[UMOUNT] Existing test mount: $MNT"
    sync -f "$MNT"
    umount "$MNT"
fi
[[ -z "$(findmnt -rn -S "$DEV" -o TARGET)" ]] || die "Device remains mounted: $DEV"

# CoPack needs exported native f2fs symbols. Respect an already loaded cf2fs
# so we never hot-swap modules unnecessarily.
if ! lsmod | grep -q '^f2fs '; then
    echo '[MODULE] modprobe f2fs'
    modprobe f2fs
fi
if ! lsmod | grep -q '^cf2fs '; then
    echo '[MODULE] insmod cf2fs.ko'
    insmod "$ROOT/cf2fs.ko"
else
    echo '[MODULE] Existing cf2fs is loaded; verifying the interface on each mount.'
fi

printf 'dataset,algorithm,worker_count,source_files,source_bytes,full_cluster_upper_bound,total_clusters,f2fs_not_worth,copack_fallback,rescued_clusters,successful_pairs,extra_raw_clusters,incomplete_raw_attempts,f2fscomp_equiv_rate_pct,copack_actual_rate_pct\n' > "$CSV"
printf 'dataset,algorithm,system,metric,rate_pct,clusters,total_clusters\n' > "$LONG_CSV"

IDX=0
for d in "${DLIST[@]}"; do
    src="$(source_path "$d")"
    STAGE="$(mktemp -d /dev/shm/copack_fig2b.XXXXXXXX)"
    echo
    echo "[STAGE] dataset=$d: $src -> $STAGE/$d (only one dataset staged at a time)"
    cp -a --reflink=never -- "$src" "$STAGE/$d"
    staged="$STAGE/$d"

    # Mirror alice/compress.c: a complete compression cluster means FOUR
    # mapped PAGE slots, not necessarily 16 KiB of actual file bytes.
    # A last cluster with file_size % 16384 in [12289,16383] has 4 pages.
    # cluster_has_invalid_data() accepts indices below ceil(i_size/4096).
    # Therefore the OLD sum(size//16384) is not a safe upper bound.
    read -r source_files source_bytes whole_16k_clusters tail_four_page_clusters upper_bound < <(python3 - "$staged" <<'PY'
import os, stat, sys
path=sys.argv[1]
counts=[0,0,0,0]
def tally(p):
    s=os.lstat(p)
    if stat.S_ISREG(s.st_mode):
        size=s.st_size
        counts[0]+=1
        counts[1]+=size
        counts[2]+=size//16384
        counts[3]+=int(size%16384>3*4096)
if os.path.isfile(path):
    tally(path)
else:
    for root,dirs,files in os.walk(path):
        for name in files:
            tally(os.path.join(root,name))
print(*counts, counts[2]+counts[3])
PY
    )
    echo "[SOURCE] files=$source_files bytes=$source_bytes whole_16KiB_clusters=$whole_16k_clusters tail_4page_clusters=$tail_four_page_clusters page_full_cluster_upper_bound=$upper_bound"
    (( upper_bound > 0 )) || die "Dataset $d has no four-page compression candidates"

    for a in "${ALIST[@]}"; do
        IDX=$((IDX+1))
        label="${d}_${a}"
        echo
        echo "======== [$IDX/$TOTAL] CoPack $d / $a ========"
        [[ -z "$(findmnt -rn -S "$DEV" -o TARGET)" ]] || die 'Test disk unexpectedly mounted before mkfs'
        mkfs.f2fs -f -O extra_attr,compression "$DEV" > "$OUT/${label}_mkfs.log" 2>&1 || {
            cat "$OUT/${label}_mkfs.log" >&2
            die "mkfs failed ($label)"
        }
        mount -t cf2fs -o "$MOUNT_OPTS_BASE,compress_algorithm=$a" "$DEV" "$MNT"
        MOUNTED=1
        [[ "$(findmnt -n -o FSTYPE -M "$MNT")" == cf2fs ]] || die 'Unexpected filesystem type after mount'
        findmnt -T "$MNT" -o SOURCE,FSTYPE,OPTIONS | tee "$OUT/${label}_mount.txt"
        [[ -r "$STATS" ]] || die "Missing patched sysfs interface: $STATS"
        cat "$STATS" > "$OUT/${label}_before.stats"
        # Freshly mounted counters MUST start from zero.
        awk 'NF != 2 || $2 !~ /^[0-9]+$/ || $2 != 0 {bad=1} END {exit (NR != 7 || bad)}' \
            "$OUT/${label}_before.stats" || die "Counters are not fresh zeros ($label)"

        echo "[WRITE] Actual dataset bytes, 1 thread; C benchmark includes syncfs."
        "$BIN" \
            --mode write \
            --source "$staged" \
            --target "$MNT/fig2b_data" \
            --threads "$THREADS" \
            --device "$DEV" \
            --label "copack_fig2b_${label}" \
            > "$OUT/${label}_write.log" 2>&1 || {
                tail -n 70 "$OUT/${label}_write.log" >&2
                die "Dataset write or syncfs failed ($label)"
            }
        sync -f "$MNT" || die "Final syncfs failed ($label)"
        cat "$STATS" | tee "$OUT/${label}_after.stats"

        # Validate before appending ANY paper result. Fail closed on incomplete
        # writes, duplicates, missing fields, incorrect identities, or n > upper.
        python3 - "$OUT/${label}_after.stats" "$CSV" "$LONG_CSV" \
            "$d" "$a" "$source_files" "$source_bytes" "$upper_bound" <<'PY'
import csv, sys
from pathlib import Path
stats_path, wide_path, long_path, dataset, algo, nfiles, nbytes, upper = sys.argv[1:]
expected=('total_clusters','f2fs_not_worth','copack_fallback',
          'rescued_clusters','successful_pairs','extra_raw_clusters',
          'incomplete_raw_attempts')
v={}
for line in Path(stats_path).read_text().splitlines():
    fields=line.split()
    if len(fields)!=2 or fields[0] not in expected or fields[0] in v:
        raise SystemExit('INVALID fallback_stats field: '+repr(line))
    try: v[fields[0]]=int(fields[1])
    except ValueError: raise SystemExit('INVALID nonnumeric fallback_stats: '+repr(line))
if set(v)!=set(expected) or any(x<0 for x in v.values()):
    raise SystemExit('INVALID missing or negative fallback_stats')
n=v['total_clusters']; baseline=v['f2fs_not_worth']; actual=v['copack_fallback']
rescued=v['rescued_clusters']; pairs=v['successful_pairs']; extra=v['extra_raw_clusters']
if not (0<n<=int(upper)):
    raise SystemExit(f'INVALID total_clusters {n}, expected in (0,{upper}] four-page clusters; investigate duplicates or writeback')
if not (baseline<=n and actual<=n and 2*pairs<=n and rescued<=2*pairs
        and rescued<=baseline and extra<=actual):
    raise SystemExit('INVALID counter bounds')
if v['incomplete_raw_attempts']!=0:
    raise SystemExit('INVALID incomplete_raw_attempts: write did not submit every raw cluster page')
if baseline != actual + rescued - extra:
    raise SystemExit('INVALID: F2FS not worth != CoPack fallback + rescued - extra_raw')
base_pct=100*baseline/n
actual_pct=100*actual/n
row=dict(dataset=dataset,algorithm=algo,worker_count=1,source_files=nfiles,
         source_bytes=nbytes,full_cluster_upper_bound=upper,
         **v,f2fscomp_equiv_rate_pct=f'{base_pct:.6f}',
         copack_actual_rate_pct=f'{actual_pct:.6f}')
with open(wide_path,'a',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(row))
    w.writerow(row)
with open(long_path,'a',newline='',encoding='utf-8') as f:
    w=csv.writer(f)
    w.writerow((dataset,algo,'f2fscomp_equivalent','single_cluster_not_worth',
                f'{base_pct:.6f}',baseline,n))
    w.writerow((dataset,algo,'copack','actual_raw_fallback',
                f'{actual_pct:.6f}',actual,n))
print(f'[PASS] {dataset}/{algo}: {n} complete eligible clusters; '
      f'F2FS-Comp-equivalent={base_pct:.4f}% ({baseline}); '
      f'CoPack={actual_pct:.4f}% ({actual}); rescued={rescued}; pairs={pairs}')
if extra:
    print(f'[WARN] extra_raw_clusters={extra}: some raw writebacks were NOT caused by poor compression')
if dataset=='enwik9' and n!=61035:
    print(f'[WARN] enwik9 expected up to 61035 full clusters, observed {n}; review eligibility')
PY
        sync -f "$MNT" || die "Sync before unmount failed ($label)"
        umount "$MNT" || die "Unmount failed ($label)"
        MOUNTED=0
        echo "[SAVED] $CSV"
    done
    rm -rf -- "$STAGE"
    STAGE=''
done

echo
printf '[RESULT] Wide CSV: %s\n' "$CSV"
printf '[RESULT] Plot CSV: %s\n' "$LONG_CSV"
echo '[NOTE] F2FS-Comp is a single-cluster-worth EQUIVALENT inferred inside CoPack, not a separately mounted native F2FS measurement.'
