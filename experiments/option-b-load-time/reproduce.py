"""Load named export objects in one KVM guest and sample the loading tasks.

The guest runs the tree's image_export on the named objects, as the export
rule does. Every INTERVAL seconds a sampler in the guest appends, for each
image_export process, /proc/PID/stat (user and system ticks) and
/proc/PID/stack (the task's kernel stack) to /output/samples.txt. The kernel
is the tree's Native image unless --kernel-image names another one.

usage (queue: python3 -m tools.jobs submit --kvm --lane COORD -- ...):
  python3 experiments/option-b-load-time/reproduce.py --tree T --output DIR \
      [--kernel-image bzImage] [--interval 10] [--samples 60] OBJECT...
"""
import argparse
import csv
import gzip
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402

LAUNCH = '''/image_export /image.tsv /output/objects > /output/export.stdout 2> /output/export.stderr &
loader=$!
tick=0
while kill -0 $loader 2>/dev/null && [ $tick -lt {samples} ]; do
 /bin/busybox sleep {interval}
 tick=$((tick + 1))
 for task in $(/bin/busybox pidof image_export); do
  echo "sample $tick seconds $((tick * {interval})) task $task" >> /output/samples.txt
  /bin/busybox cat /proc/$task/stat >> /output/samples.txt 2>&1
  /bin/busybox cat /proc/$task/stack >> /output/samples.txt 2>&1
 done
 echo "sampler $tick"
done
if kill -0 $loader 2>/dev/null; then
 echo running > /output/export.rc
else
 wait $loader
 echo $? > /output/export.rc
fi
/bin/busybox dmesg > /output/kernel.log
'''


def objects_of(tree, names):
    """The plan lines and input files of NAMES from the tree's export batches."""
    lines, files = [], {}
    for batch in sorted((tree/'inputs/export').glob('batch-*')):
        known = json.loads((batch/'files.json').read_text())
        for line in (batch/'image.tsv').read_text().splitlines():
            fields = line.split('\t')
            if fields[0] in names:
                lines.append(line)
                for name in (fields[0], fields[4]):
                    if name != '-':
                        files[name] = known[name]
        if 'field-authority.tsv' in known:
            files['field-authority.tsv'] = known['field-authority.tsv']
    return lines, files


def samples(path):
    """One row per task sample: seconds, task, state, user and system ticks, stack."""
    rows, current = [], None
    for line in gzip.decompress(path.read_bytes()).decode(errors='replace').splitlines():
        if line.startswith('sample '):
            words = line.split()
            current = dict(seconds=int(words[3]), task=int(words[5]), state='', utime='', stime='', stack=[])
            rows.append(current)
        elif current is not None and line.startswith(str(current['task'])+' ('):
            fields = line.rsplit(') ', 1)[1].split()
            current.update(state=fields[0], utime=int(fields[11]), stime=int(fields[12]))
        elif current is not None and line.startswith('['):
            current['stack'].append(line.split('] ', 1)[-1])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kernel-image', type=Path)
    parser.add_argument('--interval', type=int, default=10)
    parser.add_argument('--samples', type=int, default=60)
    parser.add_argument('--memory-mib', type=int, default=4096)
    parser.add_argument('objects', nargs='+')
    args = parser.parse_args()
    lines, files = objects_of(args.tree, set(args.objects))
    missing = set(args.objects) - {line.split('\t')[0] for line in lines}
    if missing:
        raise SystemExit('objects absent from the tree export plan: '+' '.join(sorted(missing)))
    args.output.mkdir(parents=True, exist_ok=True)
    image = args.kernel_image or args.tree/'inputs/native.bzImage'
    with tempfile.TemporaryDirectory(prefix='option-b-', dir=args.output) as temporary:
        work = Path(temporary)
        (work/'image.tsv').write_text(''.join(line+'\n' for line in lines))
        supplied = dict(files, **{'image.tsv': str(work/'image.tsv'),
                                  'image_export': str(args.tree/'inputs/exporter/image_export')})
        launch = LAUNCH.format(interval=args.interval, samples=args.samples)
        guest(work, args.output, image, supplied, launch, 'run', memory_mib=args.memory_mib,
              timeout_seconds=args.interval*args.samples+600, retire_staging=True)
    rows = samples(args.output/'run/samples.txt.gz')
    with (args.output/'samples.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['seconds', 'task', 'state', 'utime_ticks', 'stime_ticks', 'stack'])
        for row in rows:
            writer.writerow([row['seconds'], row['task'], row['state'], row['utime'], row['stime'],
                             ' < '.join(frame.split('+')[0] for frame in row['stack'])])
    rc = gzip.decompress((args.output/'run/export.rc.gz').read_bytes()).decode().strip()
    print(json.dumps(dict(image=str(image), objects=args.objects, export_rc=rc, samples=len(rows))))


if __name__ == '__main__':
    main()
