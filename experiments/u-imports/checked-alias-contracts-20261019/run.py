#!/usr/bin/env python3
"""Replay only WK's two U regressions with unchanged image and source bodies."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT/'.build/u-const-forwarding-20261019'
RAW = ROOT/'results/u-const-forwarding-20261019'
EPOCH = ROOT/'results/wk-open-image-20261019T033119Z'
TOOLS = ROOT/'.build/wk-whole-kernel/wk-open-image-20261019T033119Z'
IMAGE = Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
NAMES = {2019:'lapic_timer_broadcast', 2167:'nmi_raise_cpu_backtrace'}


def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data))


def run(label, argv):
    argv = list(map(str, argv))
    p = subprocess.run(argv, capture_output=True,
                       env=dict(os.environ, EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux')))
    packed(RAW/(label+'.log.gz'), json.dumps(dict(argv=argv, rc=p.returncode)).encode()+
           b'\n'+p.stdout+p.stderr)
    p.check_returncode()
    return p.stdout


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    rows = []
    for arm, plugin in [('before', WORK/'types-before.so'), ('after', WORK/'types.so')]:
        for original, name in NAMES.items():
            index = len(rows)+1
            directory = WORK/arm/str(original)
            directory.mkdir(parents=True, exist_ok=True)
            source = WORK/(str(original)+'.bc')
            source.write_bytes(gzip.decompress((EPOCH/'units'/(str(original)+'.bc.gz')).read_bytes()))
            unit = directory/'unit.bc'
            label = arm+'-'+str(original)
            run(label+'-contract', ['opt-18', '-load-pass-plugin='+str(plugin),
                '-passes=ebpfos-btf-native-object-arguments,verify', source, '-o', unit])
            run(label+'-body', ['llvm-diff-18', source, unit])
            run(label+'-driver', [TOOLS/'driver', '--input', unit, '--entry', name,
                '--btf', IMAGE/'vmlinux', '--published-contracts', '--out', directory/'load.bc'])
            run(label+'-codegen', [TOOLS/'bpf-codegen', '-mtriple=bpf', '-mcpu=v4',
                '-filetype=obj', directory/'load.bc', '-o', directory/'load.o'])
            fields = set()
            for role, incoming in [('source', source), ('load', directory/'load.bc')]:
                run(label+'-'+role+'-fields', [TOOLS/'field-tool', '--input', incoming,
                    '--btf', IMAGE/'vmlinux', '--table', directory/(role+'.scalar'),
                    '--report', directory/(role+'.sites'), '--load-table', directory/(role+'.fields')])
                fields.update((directory/(role+'.fields')).read_text().splitlines()[1:])
            table = ('function\tbtf_id\toffset\tsize\n'+
                     ''.join(row+'\n' for row in sorted(fields))).encode()
            obj = (directory/'load.o').read_bytes()
            packed(RAW/'load-objects'/(str(index)+'.o.gz'), obj)
            packed(RAW/'link'/str(index)/'field-authority.tsv.gz', table)
            packed(RAW/(label+'-terminal.bc.gz'), unit.read_bytes())
            rows.append(dict(arm=arm, function=name, original_id=original, load_id=index,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                authority_sha256=hashlib.sha256(table).hexdigest(),
                object_sha256=hashlib.sha256(obj).hexdigest(), source_instructions_changed=0))
    sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
    spec = importlib.util.spec_from_file_location('alias_scoped_wk', ROOT/'experiments/wk-whole-kernel/run.py')
    wk = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = wk
    spec.loader.exec_module(wk)
    wk.ROOT = ROOT
    wk.KERNEL_BUILD = IMAGE
    wk.BPF_CPU = 'v4'
    for name in ['loader', 'result-codec']:
        path = WORK/name
        if not path.exists():
            path.symlink_to(TOOLS/name)
    (RAW/'kvm').mkdir(exist_ok=True)
    values = wk.guest(WORK, RAW, list(range(1, len(rows)+1)), 'regressions', 4)
    for row in rows:
        value = values[row['load_id']]
        verdict = dict(function=row['function'])
        wk.apply_verdict(verdict, value, value['verifier_log'], value['libbpf_log'])
        row.update(verdict=verdict)
    packed(RAW/'verdicts.json.gz', json.dumps(rows, indent=2).encode())
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
