#!/usr/bin/env python3
"""Join six selected closure blockers to existing, separate-native results."""
import argparse
import csv
import gzip
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
PROTO = HERE.parent
TARGETS = {
    '_find_next_zero_bit': 'bitmap-zero-verified-steps',
    'pcpu_chunk_refresh_hint': 'percpu-hint-verified-steps',
    '_find_last_bit': 'bitmap-last-verified-steps',
    'ktime_get_coarse_real_ts64_mg': 'coarse-clock-verified-steps',
    'strcmp': 'strcmp-verified-steps',
    '__lookup_mnt': 'mount-lookup-verified-steps',
}


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def write(path, data):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    assert path.stat().st_size <= 1000000


def describe_source(raw):
    raw.mkdir(parents=True, exist_ok=True)
    functions = [name for name in TARGETS if name != '_find_last_bit']
    with tempfile.TemporaryDirectory(prefix='busybox-shapes-') as folder:
        leaf = Path(folder)/'leaves.bc'
        command = ['llvm-extract-18', '--recursive', *['--func='+name for name in functions],
                   '/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc', '-o', str(leaf)]
        result = subprocess.run(command, capture_output=True)
        (raw/'extraction.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=result.returncode,
             scope='five selected source descriptions; no compiler/admission batch')).encode()+b'\n'+result.stdout+result.stderr))
        result.check_returncode()
        ir = subprocess.check_output(['llvm-dis-18', str(leaf), '-o', '-'], text=True)
        bodies = []
        for chunk in ir.split('define ')[1:]:
            body = 'define '+chunk[:chunk.index('\n}')+2]
            name = body.split('@',1)[1].split('(',1)[0]
            if name in functions or name in ('pcpu_next_md_free_region', 'pcpu_block_update'):
                bodies.append('\n'.join(line.split(', !dbg')[0] for line in body.splitlines() if 'llvm.dbg.' not in line))
        (raw/'source-bodies.ll.gz').write_bytes(gzip.compress('\n\n'.join(bodies).encode()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=HERE)
    parser.add_argument('--raw', type=Path, default=ROOT/'results/proto-busybox-next-layer-shapes-20261013')
    parser.add_argument('--describe-source', action='store_true', help='extract five source descriptions into a fresh raw folder')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.describe_source:
        describe_source(args.raw)
    selected = [row for row in rows(ROOT/'docs/history/wk-runs/wk-busybox-next-layer-20261013.csv')
                if row['scope'] == 'hypothetical next layer' and row['cause'].startswith(('loop_bound:', 'verifier_limit:'))]
    assert {row['function'] for row in selected} == set(TARGETS)
    joined = []
    for current in selected:
        name = current['function']
        directory = PROTO/TARGETS[name]
        assert '## Exact compiler shape for U' in (directory/'README.md').read_text()
        cases = rows(directory/'cases.csv')
        native = rows(directory/'native.csv')
        measured = rows(directory/'measurements.csv')
        for result in measured:
            q = int(result['quantum'])
            if not q:
                continue
            assert result['load_rc'] == '0' and result['errors'] == '0' and result['limit'] == '1000000'
            observations = [row for row in cases if int(row['quantum']) == q]
            assert len(observations) == len(native) == int(result['cases'])
            assert all(int(value) == 0 for row in observations for key,value in row.items()
                       if key.endswith('_errors') or key == 'faults')
            assert sum(int(row['pending']) for row in observations) == int(result['pending'])
            if name != 'strcmp':
                assert result['independently_verified_step'] == '1'
            reads = sum(int(row.get('read_count', row.get('reads', 0))) for row in observations)
            events = sum(int(row.get('events', 0)) for row in observations)
            writes = sum(int(row.get('writes', 0)) for row in observations)
            if name == 'ktime_get_coarse_real_ts64_mg':
                events = int(result['reads'])
                reads = int(result['global_reads']) + int(result['output_reads'])
                writes = int(result['output_writes'])
            joined.append(dict(rank=current['rank'], function=name,
                               hypothetical_BusyBox_paths=current['BusyBox_paths_blocked'],
                               wk_run='wk-20261012T212637Z', wk_cause=current['cause'], wk_state=current['state'],
                               prototype=TARGETS[name], quantum=q, load_rc=0,
                               primitive_admission='entry context' if name == 'strcmp' else 'independent named global',
                               group_independent=result.get('independently_verified_group', result.get('independent_group', '')),
                               processed=result['processed'], limit=result['limit'], record_bytes=result['record_bytes'],
                               native_cases=len(native), comparisons=len(observations), pending=result['pending'],
                               ordered_reads=reads if name != 'strcmp' else 'unmeasured',
                               ordered_writes=writes if name != 'strcmp' else 'unmeasured',
                               ordered_events=events if events else '', errors=0,
                               evidence=f'../{TARGETS[name]}/README.md#exact-compiler-shape-for-u', raw=result['raw'],
                               raw_retained=int((ROOT/result['raw']).exists() or Path(str(ROOT/result['raw'])+'.tar.gz').exists()),
                               compiler_integration='pending U', whole_image_gain='unmeasured'))
    assert len(joined) == 12
    write(args.out/'busybox-next-layer.csv', joined)
    # These are descriptions of the retained canonical source, not new loads.
    source = gzip.decompress((args.raw/'source-bodies.ll.gz').read_bytes()).decode()
    bodies = {match.group(1):match.group(0) for match in re.finditer(r'define [^\n]+@([^ (]+)\([^\n]*\{\n.*?\n\}', source, re.S)}
    specifications = [
        ('_find_next_zero_bit','_find_next_zero_bit','20','.preheader',1,'save advanced word index; next header advances/checks extent before another read'),
        ('pcpu_chunk_refresh_hint','pcpu_chunk_refresh_hint','.preheader','.preheader',1,'after update and next-region search; retain new bit_off/bits and written hints'),
        ('pcpu_chunk_refresh_hint','pcpu_next_md_free_region','47','15',2,'two inlined copies; retain block cursor/index, block offset and accumulated bits'),
        ('ktime_get_coarse_real_ts64_mg','ktime_get_coarse_real_ts64_mg','.loopexit','4',1,'after timestamp stores and failed sequence validation; retain pre-loop floor'),
        ('ktime_get_coarse_real_ts64_mg','ktime_get_coarse_real_ts64_mg','.preheader','.preheader',1,'odd-sequence wait; retain floor and sequence state'),
        ('strcmp','strcmp','12','3',1,'equal nonzero bytes; save both incremented pointers'),
        ('__lookup_mnt','__lookup_mnt','28','.preheader',1,'failed match and non-NULL next read; save next node and both search keys'),
    ]
    descriptions = []
    for root, function, latch, header, copies, rule in specifications:
        body = bodies[function]
        block = re.search(r'^'+re.escape(latch)+r':[^\n]*\n(.*?)(?=^\S[^\n]*:|^\})', body, re.M|re.S)
        assert block and 'label %'+header in block.group(1)
        descriptions.append(dict(root=root, source_function=function, source_latch=latch, source_header=header,
                                 copies_after_inlining=copies, rule=rule, source_body_lines=len(body.splitlines()),
                                 source='canonical linked-ir.bc; unwrapped source blocks',
                                 new_compilations=0, new_KVM_runs=0, raw=str(args.raw)))
    write(args.out/'busybox-next-layer-shapes.csv', descriptions)
    record = dict(selected_functions=len(selected), forms=len(joined),
                  comparisons=sum(int(row['comparisons']) for row in joined),
                  ordered_read_functions=5, result_only_functions=['strcmp'],
                  independently_checked_primitives=5, strcmp_primitive='entry-context checks; named group only',
                  raw_source_functions=len(bodies), source_edges=len(descriptions),
                  new_KVM_runs=0, new_compilations=0,
                  scope='existing measurements plus source descriptions; overlapping hypothetical rank')
    (args.raw/'readback.json.gz').write_bytes(gzip.compress(json.dumps(record).encode(), mtime=0))
    (args.raw/'busybox-next-layer.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
