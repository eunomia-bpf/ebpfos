"""Per-shard table of a `ebpfos vm --publish-image` run, read from its output folder (vm/).

usage: python3 summarize.py OUTPUT_DIR [PLAN_DIR]
Prints one row per shard: definitions, loader progress (objects started / finished), programs
loaded per tier, definitions without a program (pipeline_bugs), first-attempt rejection errnos,
entries linked and restored, seconds from the progress marks; then the guest kernel's
out-of-memory kills and the verifier's `too large` lines.
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
vm = out/'vm' if (out/'vm').is_dir() else out
plan = Path(sys.argv[2]) if len(sys.argv) > 2 else None


def text(name):
    return gzip.decompress((vm/(name+'.gz')).read_bytes()).decode(errors='replace')


marks = {}
previous = 0.0
for line in text('progress.txt').splitlines():
    fields = line.split()
    marks[fields[0]] = (float(fields[1]), float(fields[1])-previous)
    previous = float(fields[1])
print('shard\tdefs\tobj_started\tobj_loaded\tloaded_verified\tloaded_trusted\tpipeline_bugs\tfirst_errno\tlinked\trestored\tseconds\ttoo_large\tverification_s')
total = collections.Counter()
errnos = collections.Counter()
verification = 0.0
for path in sorted(vm.glob('shard-*.json.gz')):
    name = path.name.removesuffix('.json.gz')
    receipt = json.loads(gzip.decompress(path.read_bytes()))
    log = text(name+'.out')
    started = len(re.findall(r'^loading\t', log, re.M))
    finished = len(re.findall(r'^loaded\t', log, re.M))
    errno = collections.Counter(re.findall(r'^verified rejection\t\S+\t(-\d+)', log, re.M))
    large = log.count('BPF program is too large')
    seconds = sum(float(v) for v in re.findall(r'^verification time (\d+) usec', log, re.M))/1e6
    definitions = len((plan/(name+'.tsv')).read_text().splitlines()) if plan else len(receipt['functions'])
    row = dict(defs=definitions, started=started, finished=finished, verified=receipt['loaded_programs']['verified'],
               trusted=receipt['loaded_programs']['trusted'], bugs=receipt['pipeline_bugs'],
               linked=receipt['linked_entries'], restored=receipt['restored_entries'], large=large)
    total.update(row)
    errnos.update(errno)
    verification += seconds
    print('\t'.join(str(v) for v in (name, definitions, started, finished, row['verified'], row['trusted'], row['bugs'],
          ','.join('%s:%d' % kv for kv in sorted(errno.items())), row['linked'], row['restored'],
          '%.1f' % marks[name][1], large, '%.1f' % seconds)))
print('total\t'+'\t'.join('%s=%d' % kv for kv in total.items()))
print('first-attempt errnos	'+','.join('%s:%d' % kv for kv in sorted(errnos.items())))
print('verification time of the logged attempts (s)	%.1f' % verification)
kernel = text('kernel.log')
kills = re.findall(r'Out of memory: Killed process (\d+) \((\S+)\) total-vm:(\d+)kB, anon-rss:(\d+)kB', kernel)
print('out-of-memory kills in the guest kernel log: %d' % len(kills))
for pid, comm, vsz, rss in kills:
    print('  pid %s %s anon-rss %s kB' % (pid, comm, rss))
