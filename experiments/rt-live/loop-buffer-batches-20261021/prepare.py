#!/usr/bin/env python3
"""Prepare source-loop closures and descriptor operations, without a whole-image batch."""
from pathlib import Path
import argparse, gzip, hashlib, json, subprocess
p = argparse.ArgumentParser()
p.add_argument('--work', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--null-pass', type=Path)
p.add_argument('--roots', nargs='+', default=['pt_topa_entry_for_page','find_prev_entry','__bpf_strtoull','bpf_dynptr_adjust','bpf_dynptr_clone','bpf_dynptr_check_size','sha256_init'])
p.add_argument('--loop-pass', type=Path, default=Path('.build/p-source-loop-forest-20261020/after-loop-counts.so'))
p.add_argument('--storage-pass', type=Path)
p.add_argument('--preparation', nargs='+', type=Path,
    default=[Path('results/p-source-loop-forest-20261020/after/preparation.json')])
p.add_argument('--unit-root', type=Path, default=Path('results/p-source-loop-forest-20261020/after/units'))
p.add_argument('--linker', type=Path, default=Path('.build/p-source-loop-forest-20261020/after-linker'))
a = p.parse_args()
w, r = a.work.resolve(), a.out.resolve()
w.mkdir(parents=True, exist_ok=True)
r.mkdir(parents=True, exist_ok=True)
u = w / 'units'
u.mkdir(exist_ok=True)

def run(label, argv):
    argv = list(map(str, argv))
    q = subprocess.run(argv, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=q.returncode, stdout=q.stdout.decode(errors='replace'), stderr=q.stderr.decode(errors='replace'))).encode()))
    print(label, q.returncode, q.stdout.decode()[-700:], q.stderr.decode()[-1300:], flush=True)
    q.check_returncode()

roots = a.roots
preps = []
for path in a.preparation:
    preps += json.loads(path.read_text())
preps += [dict(id=i,function=n,partial_compiled_members=[n])for i,n in [(8852,'bpf_dynptr_adjust'),(8853,'bpf_dynptr_clone'),(9006,'bpf_dynptr_check_size'),(15440,'sha256_init')]]
selected = [next(v for v in preps if v['function'] == name) for name in roots]
helpers = ['bpf_iter_num_new', 'bpf_iter_num_next', 'bpf_iter_num_destroy']
names = set(helpers)
for v in selected:
    names.update(v['partial_compiled_members'])
inventory = {}
for name in names:
    for line in Path('results/p-pointer-results-20261020/units.tsv').read_text().splitlines():
        i, function, old = line.split('\t')
        if function == name:
            inventory[name] = (int(i), a.unit_root / (i + '.bc.gz'))
            break
assert inventory.keys() == names
for name, (i, source) in inventory.items():
    raw = source.read_bytes()
    (r / f'{i}-input.bc.gz').write_bytes(raw)
    (u / f'{i}-input.bc').write_bytes(gzip.decompress(raw))
manifest = []
for v in selected:
    i, name = v['id'], v['function']
    d = w / str(i)
    d.mkdir(exist_ok=True)
    members = sorted(set(v['partial_compiled_members'] + helpers))
    (d / 'members').write_text(''.join(n + '\n' for n in members))
    (d / 'units.tsv').write_text('function\tunit\n' + ''.join(n + '\t' + str(u / f'{inventory[n][0]}-input.bc') + '\n' for n in members))
    run('compose-' + str(i), [a.linker.resolve(), '--compiled-units', '--units', d / 'units.tsv', '--members', d / 'members', '--entry', name, '--out', d / 'component.bc', '--graph', d / 'graph.tsv'])
    if a.loop_pass:
        run('source-bounds-' + str(i), ['opt-18', '-load-pass-plugin=' + str(a.loop_pass.resolve()),
            '-passes=function(loop-simplify),ebpfos-source-loop-iterators,function(loop-simplify,ebpfos-exact-loop-counts),verify',
            d / 'component.bc', '-o', d / 'bounded.bc'])
        (d / 'component.bc').write_bytes((d / 'bounded.bc').read_bytes())
    raw = (d / 'component.bc').read_bytes()
    (r / f'{i}-composed.bc.gz').write_bytes(gzip.compress(raw))
    (u / f'{i}.bc').write_bytes(raw)
    manifest.append(dict(id=i, function=name, module='kernel', status='retained', ir_sha256=hashlib.sha256(raw).hexdigest()))
(w / 'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv = json.loads(gzip.decompress(Path('results/rt-unicode-batches-20261020-01/complete-entry-command.json.gz').read_bytes()))['argv']
for flag, value in [('--manifest', w / 'manifest.json.gz'), ('--units', u), ('--work', w / 'prepare'), ('--out', r / 'prepare')]:
    argv[argv.index(flag) + 1] = str(value)
argv[argv.index('--native-pass')+1]=str(Path('.build/p-incoming-record-bits-20261020/after-types.so').resolve())
argv[argv.index('--null-pass') + 1] = str((a.null_pass or Path('.build/rt-array-query-batches-20261020-01/null-checks.so')).resolve())
if a.storage_pass:argv[argv.index('--storage-pass')+1]=str(a.storage_pass.resolve())
run('prepare', argv)
