"""Measure native pipe-policy headroom with unchanged BusyBox applications."""
from pathlib import Path
import gzip, json, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.pipeline import guest


def main():
    state = json.loads((ROOT / '.build/wk-whole-kernel/agent-pipe-current.json').read_text())
    raw, work = map(Path, [state['raw'], state['build']])
    out = raw / 'native-headroom'
    out.mkdir(exist_ok=True)
    plan = dict(boots=2, warmup_pairs=2, measured_pairs=24, sizes=[65536, 1048576],
        reverse_alternate_pairs=True, stream_bytes=8388608, clock='CLOCK_MONOTONIC',
        scope='native Linux only;no compiled proposal or entry witness;setup API and full dd|cmp pipeline distinct')
    (raw / 'native-headroom-plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode(), mtime=0))
    (HERE / 'native-headroom-plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    script = '''/bin/busybox --install -s /bin
pair=0
while [ "$pair" -lt 26 ]; do
 if [ $((pair % 2)) -eq 0 ]; then sizes="65536 1048576"; else sizes="1048576 65536"; fi
 for size in $sizes; do
  /pipe-job "$size" "/output/pair-$pair-$size" > "/output/pair-$pair-$size.log" 2>&1
  rc=$?
  echo "$pair,$size,$rc" >> /output/jobs.csv
  if [ "$rc" -ne 0 ]; then echo "$rc" > /output/controller.rc; exit "$rc"; fi
 done
 pair=$((pair + 1))
done
echo 0 > /output/controller.rc
'''
    (raw / 'native-runner.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    for index in range(2):
        begin = time.monotonic_ns()
        guest(work / 'native-guests', out, Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage'),
            {'pipe-job': work / 'pipe-job'}, script, 'native-' + str(index),
            memory_mib=4096, timeout_seconds=600, retire_staging=True)
        (out / ('native-' + str(index) + '-host.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            elapsed_ns=time.monotonic_ns()-begin, clock='CLOCK_MONOTONIC')).encode(), mtime=0))
        rc = int(gzip.decompress((out / ('native-' + str(index)) / 'controller.rc.gz').read_bytes()))
        assert rc == 0, rc
        print('native pipeline boot completed', index, flush=True)


if __name__ == '__main__':
    main()
