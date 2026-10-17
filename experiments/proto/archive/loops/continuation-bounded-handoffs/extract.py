#!/usr/bin/env python3
"""Compare bounded repetition of pending handoffs against separate original Linux execution."""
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
    parser.add_argument('--failed-raw', type=Path, required=True)
    parser.add_argument('--build-failure', type=Path, required=True)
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
    admissions=table('compiled/admission.csv')
    assert len(native)==1961 and len(admissions)==4
    admitted=[r for r in admissions if r['rc']=='0']
    assert len(cases)==1961*len(admitted)
    verdict = table('compiled/verdict.csv')[0]
    assert int(verdict['cases'])==len(cases) and verdict['errors']=='0'
    assert int(verdict['rejected_programs'])==4-len(admitted)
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

    actual=stream('compiled/events.bin',cases)
    for c,trace in zip(cases,actual):
        ident=int(c['id']);n=native[ident];bound=int(c['bound']);moves=int(c['handoffs'])
        assert all(c[k]==n[k] for k in ('id','input_bytes','accept_bytes','null_accept','result','reads','input_reads','accept_reads'))
        assert c['oracle']==n['result'] and trace==traces[ident]
        assert int(c['result_pointer'])==(0 if int(c['result'])==NULL_RESULT else int(c['input_base'])+int(c['result']))
        assert int(c['calls'])==moves//bound+3 and int(c['yields'])==moves//bound
        assert int(c['inner_calls'])==moves+3
        assert int(c['address_checks'])==int(c['inner_calls'])-1
        assert c['selector_checks']==c['inner_calls'] and c['inactive_checks']==c['calls']
        assert c['last_copy_checks']==c['yields'] and c['status']=='1'
        assert bool(int(c['first_record_base'])==int(c['last_record_base']))==(moves%2==0)
    by_bound={int(r['bound']):[c for c in cases if c['bound']==r['bound']] for r in admitted}
    control=by_bound[1]
    for bound,rows in by_bound.items():
        assert len(rows)==1961
        assert all(all(c[k]==a[k] for k in ('id','result','reads','inner_calls','handoffs')) for c,a in zip(rows,control))
    allocations=table('compiled/allocations.csv');assert len(allocations)==3*len(admitted)
    for a in admitted:
        maps=[r for r in allocations if r['variant']==a['variant']]
        assert len({r['map_id'] for r in maps})==3
        assert all(r['key_size']=='4' and r['max_entries']=='1' and r['map_type']=='2' for r in maps)
        assert {r['value_size'] for r in maps}=={'80','19520'}
    report_work=raw/'btf-report-work';report_work.mkdir(exist_ok=True)
    (report_work/'btf-layout.cpp').write_bytes((HERE / 'btf-layout.cpp').read_bytes())
    (raw/'btf-layout.cpp.gz').write_bytes(gzip.compress((HERE / 'btf-layout.cpp').read_bytes()))
    root=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
    argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(report_work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(report_work/'btf-layout')]
    built=subprocess.run(argv,capture_output=True)
    (raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=built.returncode)).encode()+b'\n'+built.stdout+built.stderr));built.check_returncode()
    def sections(data):
        # Read compiler ELF output, without editing any executable bytes.
        offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<3H',data,58)
        headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)]
        strings=data[headers[names][4]:headers[names][4]+headers[names][5]]
        return {strings[h[0]:].split(b'\0',1)[0].decode():data[h[4]:h[4]+h[5]] for h in headers if h[2]&4}
    failed=args.failed_raw;old_admissions=list(csv.DictReader(io.StringIO(read('compiled/admission.csv',failed))))
    assert read('native/control.rc',failed).strip()=='0' and read('compiled/control.rc',failed).strip()=='0'
    assert len(old_admissions)==4 and all(a['rc']=='-22' for a in old_admissions)
    assert read('compiled/verdict.csv',failed).splitlines()[1]=='0,4,0'
    measurements=[];executions=[];fields=[];functions=[];comparisons=[]
    for admission in admissions:
        v=int(admission['variant']);bound=int(admission['bound'])
        for attempt,directory in ((1,failed),(2,raw)):
            obj=report_work/f'{attempt}-{v}.o';data=gzip.decompress((directory/f'{v}.o.gz').read_bytes());obj.write_bytes(data)
            func_csv=report_work/f'{attempt}-{v}-functions.csv'
            argv=[str(report_work/'btf-layout'),str(obj),str(func_csv)];result=subprocess.run(argv,capture_output=True)
            (directory/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr));result.check_returncode()
            current=list(csv.DictReader(io.StringIO(result.stdout.decode())));assert len(current)==36
            assert all(r['record_bytes']=='80' and r['storage_bits']==r['integer_bits'] for r in current)
            if attempt==2:fields.extend(dict(variant=v,**r) for r in current)
            names=list(csv.DictReader(io.StringIO(func_csv.read_text())))
            name='handoff_entry' if attempt==1 else 'handoff_once';linkage='1' if attempt==1 else '0'
            assert next(r for r in names if r['function']==name)['linkage']==linkage
            assert all(next(r for r in names if r['function']==n)['linkage']=='1' for n in ('strpbrk_step','copy_record','probe_read','repeat_entry'))
            functions.extend(dict(attempt=attempt,variant=v,**r) for r in names)
            (directory/f'functions-{v}.csv.gz').write_bytes(gzip.compress(func_csv.read_bytes()))
        old=sections(gzip.decompress((failed/f'{v}.o.gz').read_bytes()));new=sections(gzip.decompress((raw/f'{v}.o.gz').read_bytes()))
        assert old==new
        comparisons.append(dict(variant=v,bound=bound,text_bytes=len(new['.text']),entry_bytes=len(new['tc']),executable_sections_equal=1))
        log=read(f'compiled/{v}-verifier.log')
        stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
        assert stats
        work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
        step=int("('strpbrk_step') is safe for any args" in log);reader=int("('probe_read') is safe for any args" in log);copy=int("('copy_record') is safe for any args" in log)
        if admission['rc']=='0':
            assert step and reader and copy
            assert re.search(r'Validating strpbrk_step\(\).*?R1=mem_or_null\([^\n]*sz=80\)',log,re.S)
            signature=re.search(r'Validating copy_record\(\)[^\n]*\n\d+: ([^\n]+)',log).group(1)
            assert all(re.search(r'R'+str(n)+r'=mem_or_null\([^\n]*sz=80\)',signature) for n in (1,2))
        measurements.append(dict(variant=v,bound=bound,rc=admission['rc'],errno=admission['errno'],instructions=admission['instructions'],jit_bytes=admission['jit_bytes'],processed=work,limit=limit,max_states_per_insn=maximum,total_states=total,peak_states=peak,record_bytes=80,independently_verified_step=step,independently_verified_reader=reader,independently_verified_copy=copy,map_value_bytes=admission['map_bytes'],raw=str(raw)))
        oldlog=read(f'compiled/{v}-verifier.log',failed)
        assert "Caller passes invalid args into func#1 ('handoff_entry')" in oldlog
        oldstats=re.findall(r'processed (\d+) insns \(limit (\d+)\)',oldlog)
        assert tuple(map(int,oldstats[-1]))==(7,1000000)
        if admission['rc']=='0':
            rows=by_bound[bound];execution=dict(variant=v,bound=bound,cases=len(rows))
            execution.update({k:sum(int(c[k]) for c in rows) for k in ('reads','input_reads','accept_reads','calls','yields','inner_calls','handoffs','address_checks','selector_checks','inactive_checks','last_copy_checks')})
            execution.update(maximum_reads=max(int(c['reads']) for c in rows),maximum_handoffs=max(int(c['handoffs']) for c in rows),errors=0,raw=str(raw));executions.append(execution)
    build_failed=args.build_failure
    assert json.loads(read('shape-build.log',build_failed).splitlines()[0])['rc']==1
    assert not (build_failed/'native').exists() and not (build_failed/'compiled').exists()
    attempts=[dict(attempt=1,build_rc=0,native_rc=0,compiled_rc=0,native_cases=1961,rejected_programs=4,bpf_comparisons=0,execution_errors=0,diagnostic='inherited global BTF contract; all four reject invalid call arguments after seven instructions',raw=str(failed)),
              dict(attempt=2,build_rc=1,native_rc='unrun',compiled_rc='unrun',native_cases=0,rejected_programs=0,bpf_comparisons=0,execution_errors=0,diagnostic='mixed auto pointer types in metadata helper; compiler build stopped before KVM',raw=str(build_failed)),
              dict(attempt=3,build_rc=0,native_rc=0,compiled_rc=0,native_cases=1961,rejected_programs=4-len(admitted),bpf_comparisons=len(cases),execution_errors=0,diagnostic='actual local name/linkage; executable sections unchanged; source comparisons pass',raw=str(raw))]
    tables=[('measurements.csv',measurements),('execution.csv',executions),('native.csv',native),('btf-fields.csv',fields),('functions.csv',functions),('allocations.csv',allocations),('attempts.csv',attempts),('code-comparison.csv',comparisons)]
    tables.extend((f'bound-{bound}-cases.csv',rows) for bound,rows in by_bound.items())
    for name,rows in tables:
        with (HERE/name).open('w',newline='') as out:
            writer=csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        assert (HERE/name).stat().st_size<=1000000
    print(f'{len(native):,} native cases; {len(cases):,} BPF completions; {sum(int(c["reads"]) for c in cases):,} ordered reads; zero errors')

if __name__=='__main__':main()
