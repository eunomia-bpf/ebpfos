#!/usr/bin/env python3
"""Compare separate and combined step/copy entries against separate original Linux execution."""
import argparse
import csv
import gzip
import io
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NULL_RESULT = (1 << 64) - 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw

    def read(name, directory=raw):
        return gzip.decompress((directory / (name + '.gz')).read_bytes()).decode()

    def table(name):
        return list(csv.DictReader(io.StringIO(read(name))))

    for mode in ('native', 'compiled'):
        assert read(mode + '/control.rc').strip() == '0'
    native = table('native/cases.csv')
    all_cases = table('compiled/cases.csv')
    cases = all_cases
    assert len(native) == 1961 and len(cases) == 7844
    verdict = table('compiled/verdict.csv')[0]
    assert len(all_cases) == 7844
    assert verdict['cases'] == '7844' and verdict['errors'] == '0'
    assert all(n['result'] == n['observed_result'] == n['reference'] for n in native)
    assert all(int(value) == 0 for rows in (native, cases) for row in rows
               for key, value in row.items() if key.endswith('_errors') or key == 'errors')
    assert all(c['status'] == '1' for c in cases)

    def stream(name, rows):
        data = gzip.decompress((raw / (name + '.gz')).read_bytes())
        offset = 0
        traces = []
        for row in rows:
            ident, result, count = struct.unpack_from('<3Q', data, offset)
            offset += 24
            trace = struct.unpack_from('<' + str(count) + 'Q', data, offset)
            offset += count * 8
            assert (ident, result, count) == tuple(int(row[k]) for k in ('id', 'result', 'reads'))
            traces.append(trace)
        assert offset == len(data)
        return traces

    def model(trace):
        # Replay the source's cached-byte ordering, independently of the cut.
        events = [(e >> 32, (e >> 8) & 0xffffff, e & 255) for e in trace]
        cursor = 0
        bytes_seen = {}

        def take(role, index):
            nonlocal cursor
            event = events[cursor]
            cursor += 1
            assert event[:2] == (role, index) and index < 8192
            previous = bytes_seen.setdefault((role, index), event[2])
            assert previous == event[2]
            return event[2]

        position = 0
        byte = take(0, 0)
        result = NULL_RESULT
        if byte:
            first = take(1, 0)
            while byte:
                accept_position = 0
                accepted = first
                while accepted != byte and accepted:
                    accept_position += 1
                    accepted = take(1, accept_position)
                if accepted == byte:
                    result = position
                    break
                position += 1
                byte = take(0, position)
        assert cursor == len(events)
        assert sum(e[:2] == (1, 0) for e in events) == int(events[0][2] != 0)
        return result

    traces = stream('native/oracle.bin', native)
    for ident, (n, trace) in enumerate(zip(native, traces)):
        assert int(n['id']) == ident and model(trace) == int(n['result'])
        assert sum(e >> 32 == 0 for e in trace) == int(n['input_reads'])
        assert sum(e >> 32 == 1 for e in trace) == int(n['accept_reads'])
        answer = int(n['result'])
        expected_pointer = 0 if answer == NULL_RESULT else int(n['input_base']) + answer
        assert int(n['result_pointer']) == int(n['observed_pointer']) == expected_pointer
        if n['null_accept'] == '1':
            assert ident in (400, 401) and trace == (0,) and answer == NULL_RESULT

    actual = stream('compiled/events.bin', all_cases)
    for c, trace in zip(all_cases, actual):
        ident = int(c['id'])
        n = native[ident]
        assert all(c[k] == n[k] for k in ('id', 'input_bytes', 'accept_bytes', 'null_accept', 'result', 'reads', 'input_reads', 'accept_reads'))
        assert c['oracle'] == n['result'] and trace == traces[ident]
        answer = int(c['result'])
        assert int(c['result_pointer']) == (0 if answer == NULL_RESULT else int(c['input_base']) + answer)
        assert int(c['calls']) == int(c['pending']) + 3
        assert int(c['relocations']) == int(c['pending'])
        assert int(c['address_checks']) == int(c['calls']) - 1
        assert c['inactive_checks'] == c['calls']
        assert c['copy_checks'] == c['pending']
        assert int(c['copy_calls']) == int(c['pending'])
        assert int(c['extra_copy_entries']) == int(c['host_invalidations']) == (1-int(c['joined'])) * int(c['pending'])
        assert int(c['first_record_base']) and int(c['last_record_base'])
        if int(c['pending']) % 2 == 0:
            assert c['first_record_base'] == c['last_record_base']
        else:
            assert c['first_record_base'] != c['last_record_base']
    by_variant = {v: [c for c in cases if int(c['variant']) == v] for v in (601, 616)}
    for first, grouped in ((601, 616),):
        for one, sixteen in zip(by_variant[first], by_variant[grouped]):
            assert one['id'] == sixteen['id'] and int(sixteen['pending']) == int(one['pending']) // 16

    for v, rows in by_variant.items():
        clean = [r for r in rows if r['joined'] == '0']
        dirty = [r for r in rows if r['joined'] == '1']
        assert len(clean) == len(dirty) == 1961
        for low, high in zip(clean, dirty):
            assert all(low[k] == high[k] for k in ('id', 'result', 'reads', 'calls', 'pending'))
    allocations = table('compiled/allocations.csv')
    assert len(allocations) == 6
    for v in (601, 616):
        maps = [r for r in allocations if int(r['variant']) == v]
        assert {r['role'] for r in maps} == {'record_a', 'record_b', 'source'}
        assert len({r['map_id'] for r in maps}) == 3
        assert all(r['key_size'] == '4' and r['max_entries'] == '1' and r['map_type'] == '2' for r in maps)
        assert all(r['value_size'] == '80' for r in maps if r['role'] != 'source')
    measurements = []
    executions = []
    fields = []
    root = next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
    report_work = raw / 'btf-report-work'
    report_work.mkdir(exist_ok=True)
    (report_work/'btf-layout.cpp').write_bytes((HERE / 'btf-layout.cpp').read_bytes())
    (raw/'btf-layout.cpp.gz').write_bytes(gzip.compress((HERE / 'btf-layout.cpp').read_bytes()))
    argv = ['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static',
            '-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),
            str(report_work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
            '-lelf','-lz','-lzstd','-o',str(report_work/'btf-layout')]
    built = subprocess.run(argv,capture_output=True)
    (raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=built.returncode)).encode()+b'\n'+built.stdout+built.stderr))
    built.check_returncode()
    copy_admission = table('compiled/copy-admission.csv')
    joined_admission = table('compiled/joined-admission.csv')
    for row in table('compiled/admission.csv'):
        v=int(row['variant']);q=int(row['quantum'])
        obj=report_work/f'{v}.o';obj.write_bytes(gzip.decompress((raw/f'{v}.o.gz').read_bytes()))
        reported=subprocess.run([str(report_work/'btf-layout'),str(obj)],capture_output=True)
        (raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(reported.stdout+reported.stderr));reported.check_returncode()
        current=list(csv.DictReader(io.StringIO(reported.stdout.decode())))
        assert len(current)==(48 if q==16 else 36)
        assert all(r['record_bytes']=='80' and r['storage_bits']==r['integer_bits'] for r in current)
        for arg in ('1','2'):
            copy_fields=[r for r in current if r['function']=='copy_record' and r['argument']==arg]
            assert len(copy_fields)==12
            assert [(r['byte_offset'],r['storage_bits']) for r in copy_fields]==[(str(i*8),'64') for i in range(9)]+[('72','8'),('73','8'),('74','8')]
        fields.extend(dict(variant=v,**r) for r in current)
        dump=subprocess.run(['llvm-objdump-18','-d','--no-show-raw-insn',str(obj)],capture_output=True,check=True).stdout.decode()
        (raw/f'object-{v}.log.gz').write_bytes(gzip.compress(dump.encode()))
        copier=re.search(r'<copy_record>:\n(.*?)(?=\n[0-9a-f]+ <copy_entry>:|\nDisassembly of section|\Z)',dump,re.S).group(1)
        loads=len(re.findall(r'r\d+ = \*\(u64 \*\)',copier))
        stores=len(re.findall(r'\*\(u64 \*\)[^\n]+ = r\d+',copier))
        assert loads==stores==10 and '*(u8' not in copier
        copy_row=next(r for r in copy_admission if int(r['variant'])==v)
        joined_row=next(r for r in joined_admission if int(r['variant'])==v)
        for kind,admission,logname in [('step',row,f'compiled/{v}-verifier.log'),('copy',copy_row,f'compiled/{v}-copy-verifier.log'),('joined',joined_row,f'compiled/{v}-joined-verifier.log')]:
            log=read(logname)
            stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
            assert stats and admission['rc']=='0'
            work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
            verified_step=int("('strpbrk_step') is safe for any args" in log)
            verified_reader=int("('probe_read') is safe for any args" in log)
            verified_group=int("('parser_group_16') is safe for any args" in log)
            verified_copy=int("('copy_record') is safe for any args" in log)
            if kind in ('step','joined'):
                assert verified_step and verified_reader and verified_group==int(q==16)
                assert re.search(r'Validating strpbrk_step\(\).*?R1=mem_or_null\([^\n]*sz=80\)',log,re.S)
            if kind in ('copy','joined'):
                assert verified_copy
                signature=re.search(r'Validating copy_record\(\)[^\n]*\n\d+: ([^\n]+)',log).group(1)
                assert re.search(r'R1=mem_or_null\([^\n]*sz=80\)',signature) and re.search(r'R2=mem_or_null\([^\n]*sz=80\)',signature)
            measurements.append(dict(variant=v,quantum=q,program=kind,load_rc=admission['rc'],
                instructions=admission['instructions'],jit_bytes=admission['jit_bytes'],processed=work,limit=limit,
                max_states_per_insn=maximum,total_states=total,peak_states=peak,record_bytes=80,
                independently_verified_step=verified_step,independently_verified_reader=verified_reader,
                independently_verified_group=verified_group,independently_verified_copy=verified_copy,
                copy_word_loads=loads if kind in ('copy','joined') else 0,copy_word_stores=stores if kind in ('copy','joined') else 0,
                map_value_bytes=row['map_bytes'],raw=str(raw)))
        for mode in ('0','1'):
            selected=[c for c in by_variant[v] if c['joined']==mode]
            execution=dict(variant=v,quantum=q,entry='joined' if mode=='1' else 'separate',cases=len(selected),record_bytes=80)
            execution.update({k:sum(int(c[k]) for c in selected) for k in ('reads','input_reads','accept_reads','calls','pending','relocations','address_checks','inactive_checks','copy_calls','copy_checks','extra_copy_entries','host_invalidations')})
            execution.update(total_bpf_entries=execution['calls']+execution['extra_copy_entries'],bytes_copied=execution['relocations']*80,
                errors=sum(int(value) for c in selected for key,value in c.items() if key.endswith('_errors')),raw=str(raw))
            executions.append(execution)
    attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,native_cases=1961,bpf_comparisons=len(cases),diagnostic='combined pending step, copy, invalidation and selection; zero differences',raw=str(raw))]
    for name,rows in [('measurements.csv',measurements),('execution.csv',executions),
            ('separate-cases.csv',[r for r in cases if r['joined']=='0']),
            ('joined-cases.csv',[r for r in cases if r['joined']=='1']),
            ('native.csv',native),('btf-fields.csv',fields),('allocations.csv',allocations),('attempts.csv',attempts)]:
        with (HERE/name).open('w',newline='') as out:
            writer=csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        assert (HERE/name).stat().st_size<=1000000
    print(f'{len(native):,} native cases; {len(cases):,} BPF completions; {sum(int(c["reads"]) for c in cases):,} ordered reads; zero errors')

if __name__=='__main__':main()
