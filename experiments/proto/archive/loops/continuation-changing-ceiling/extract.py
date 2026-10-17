#!/usr/bin/env python3
"""Compare changing ceiling schedules for a saved Linux loop against separate original Linux execution."""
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
    admissions=table('compiled/admission.csv')
    assert len(native)==1961 and len(admissions)==5
    admitted=[r for r in admissions if r['rc']=='0']
    assert len(cases)==1961*len(admitted)
    verdict = table('compiled/verdict.csv')[0]
    assert int(verdict['cases'])==len(cases) and verdict['errors']=='0'
    assert int(verdict['rejected_programs'])==5-len(admitted)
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
        ident=int(c['id']);n=native[ident];schedule=int(c['schedule']);moves=int(c['handoffs'])
        assert all(c[k]==n[k] for k in ('id','input_bytes','accept_bytes','null_accept','result','reads','input_reads','accept_reads'))
        assert c['oracle']==n['result'] and trace==traces[ident]
        assert int(c['result_pointer'])==(0 if int(c['result'])==NULL_RESULT else int(c['input_base'])+int(c['result']))
        assert int(c['calls'])==int(c['source_entries'])+2 and int(c['yields'])==int(c['source_entries'])-1
        assert int(c['inner_calls'])==moves+3
        assert int(c['address_checks'])==int(c['inner_calls'])-1
        assert c['selector_checks']==c['inner_calls'] and c['inactive_checks']==c['calls']
        assert c['last_copy_checks']==c['yields'] and c['status']=='1'
        assert bool(int(c['first_record_base'])==int(c['last_record_base']))==(moves%2==0)
    by_variant={int(r['variant']):[c for c in cases if c['variant']==r['variant']] for r in admitted}
    control=by_variant[2000]
    for variant,rows in by_variant.items():
        assert len(rows)==1961
        assert all(all(c[k]==a[k] for k in ('id','result','reads','inner_calls','handoffs')) for c,a in zip(rows,control))
    allocations=table('compiled/allocations.csv');assert len(allocations)==3*len(admitted)
    for a in admitted:
        maps=[r for r in allocations if r['variant']==a['variant']]
        assert len({r['map_id'] for r in maps})==3
        assert all(r['key_size']=='4' and r['max_entries']=='1' and r['map_type']=='2' for r in maps)
        assert {r['value_size'] for r in maps}=={'80','25672'}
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
    measurements=[];executions=[];fields=[];functions=[];comparisons=[];payloads={}
    for admission in admissions:
        v=int(admission['variant']);schedule=int(admission['schedule']);global_helper=v>=700
        obj=report_work/f'{v}.o';data=gzip.decompress((raw/'1000.o.gz').read_bytes());obj.write_bytes(data)
        func_csv=report_work/f'{v}-functions.csv'
        argv=[str(report_work/'btf-layout'),str(obj),str(func_csv)];result=subprocess.run(argv,capture_output=True)
        (raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr));result.check_returncode()
        current=list(csv.DictReader(io.StringIO(result.stdout.decode())));assert len(current)==36
        assert all(r['record_bytes']=='80' and r['storage_bits']==r['integer_bits'] for r in current)
        fields.extend(dict(variant=v,**r) for r in current)
        names=list(csv.DictReader(io.StringIO(func_csv.read_text())))
        handoff=next(r for r in names if r['function']=='handoff_once')
        assert handoff['linkage']==str(int(global_helper)) and handoff['arguments']==str(int(not global_helper))
        assert all(next(r for r in names if r['function']==n)['linkage']=='1' for n in ('strpbrk_step','copy_record','probe_read','repeat_entry'))
        functions.extend(dict(variant=v,**r) for r in names)
        (raw/f'functions-{v}.csv.gz').write_bytes(gzip.compress(func_csv.read_bytes()))
        payloads[v]=sections(data)
        log=read(f'compiled/{v}-verifier.log')
        stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
        assert stats
        work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
        step=int("('strpbrk_step') is safe for any args" in log);reader=int("('probe_read') is safe for any args" in log);copy=int("('copy_record') is safe for any args" in log)
        independent_handoff=int("('handoff_once') is safe for any args" in log)
        if admission['rc']=='0':
            assert step and reader and copy and independent_handoff==int(global_helper)
            assert re.search(r'Validating strpbrk_step\(\).*?R1=mem_or_null\([^\n]*sz=80\)',log,re.S)
            signature=re.search(r'Validating copy_record\(\)[^\n]*\n\d+: ([^\n]+)',log).group(1)
            assert all(re.search(r'R'+str(n)+r'=mem_or_null\([^\n]*sz=80\)',signature) for n in (1,2))
        measurements.append(dict(variant=v,object=1000,schedule=schedule,rc=admission['rc'],errno=admission['errno'],instructions=admission['instructions'],jit_bytes=admission['jit_bytes'],processed=work,limit=limit,max_states_per_insn=maximum,total_states=total,peak_states=peak,record_bytes=80,independently_verified_step=step,independently_verified_reader=reader,independently_verified_copy=copy,independently_verified_handoff=independent_handoff,global_handoff=int(global_helper),handoff_arguments=int(not global_helper),map_value_bytes=admission['map_bytes'],raw=str(raw)))
        if admission['rc']=='0':
            rows=by_variant[v];execution=dict(variant=v,object=1000,schedule=schedule,global_handoff=int(global_helper),cases=len(rows))
            execution.update({k:sum(int(c[k]) for c in rows) for k in ('reads','input_reads','accept_reads','calls','yields','inner_calls','handoffs','address_checks','selector_checks','inactive_checks','last_copy_checks')})
            execution.update(maximum_reads=max(int(c['reads']) for c in rows),maximum_handoffs=max(int(c['handoffs']) for c in rows),errors=0,raw=str(raw));executions.append(execution)
    prior=Path('results/proto-continuation-runtime-ceiling-20261012-02/1000.o.gz')
    historical=sections(gzip.decompress(prior.read_bytes()))
    current=sections(gzip.decompress((raw/'1000.o.gz').read_bytes()))
    assert historical==current
    comparisons.append(dict(object=1000,prior_object=str(prior),text_bytes=len(current['.text']),entry_bytes=len(current['tc']),all_executable_equal=1))
    entry_ir=read('1000.ll').split('define i32 @repeat_entry',1)[1]
    ceiling_word=int(re.search(r'entry:\n\s+%\d+ = load i64, ptr getelementptr \(i64, ptr @storage, i64 (\d+)\)',entry_ir).group(1))
    assert ceiling_word*8==25664
    layouts=[]
    for variant in (1000,):
        tape,words,size=map(int,re.search(r'^diagnostic_layout,(\d+),(\d+),(\d+)$',read(f'shape-{variant}.log'),re.M).groups())
        assert (tape,words,size)==(21568,512,25672)
        layouts.append(dict(object=variant,tape_offset=tape,tape_words=words,ceiling_offset=ceiling_word*8,store_bytes=size,trace_events=512,raw=str(raw)))
    def quota(schedule,entry,ident):
        if schedule==0:return 128
        if schedule==1:return 128 if entry%2 else 1
        if schedule==2:return 1 if entry%2 else 128
        if schedule==3:return (1,8,32,127,128)[entry%5]
        x=((ident+1)*0x9e3779b9 ^ (entry+1)*0x85ebca6b)&0xffffffff
        x^=x>>16;x=(x*0x7feb352d)&0xffffffff;x^=x>>15
        return (x&127)+1
    data=gzip.decompress((raw/'compiled/entries.bin.gz').read_bytes());offset=0
    checkpoints=[]
    for c in cases:
        ident=int(c['id']);schedule=int(c['schedule']);moves=int(c['handoffs']);remaining=moves
        limits=[];phases=[0,0];executed=0;changes=0;previous=0
        for entry in range(int(c['source_entries'])):
            event=struct.unpack_from('<9Q',data,offset);offset+=72
            v,event_id,event_index,limit,count,status,completed,phase,result=event
            assert (v,event_id,event_index,limit)==(int(c['variant']),ident,entry,quota(schedule,entry,ident))
            assert 1<=limit<=128
            limits.append(limit);changes+=bool(entry and limit!=previous);previous=limit
            if remaining>=limit:
                remaining-=limit;executed+=limit
                assert status==0 and count==limit and phase in (1,2) and result==0xdeadbeef
                phases[phase-1]+=1
            else:
                assert entry+1==int(c['source_entries']) and status==1 and count==remaining+1 and phase==3 and result==int(c['result_pointer'])
                executed+=remaining;remaining=0
            assert completed==executed
        assert remaining==0 and executed==moves
        assert int(c['ceiling_changes'])==changes and int(c['ceiling_sum'])==sum(limits)
        assert int(c['minimum_ceiling'])==min(limits) and int(c['maximum_ceiling'])==max(limits) and int(c['last_ceiling'])==limits[-1]
        checkpoints.append(dict(variant=c['variant'],schedule=schedule,id=ident,source_entries=len(limits),ceiling_changes=changes,ceiling_sum=sum(limits),pending_phase_one=phases[0],pending_phase_two=phases[1],completed_handoffs=executed,errors=0))
    assert offset==len(data)
    for e in executions:
        rs=[c for c in cases if c['variant']==str(e['variant'])]
        e.update(source_entries=sum(int(c['source_entries']) for c in rs),ceiling_changes=sum(int(c['ceiling_changes']) for c in rs),ceiling_sum=sum(int(c['ceiling_sum']) for c in rs),minimum_ceiling=min(int(c['minimum_ceiling']) for c in rs),maximum_ceiling=max(int(c['maximum_ceiling']) for c in rs))
    attempts=[dict(attempt=1,build_rc=0,native_rc=0,compiled_rc=0,native_cases=1961,rejected_programs=5-len(admitted),bpf_comparisons=len(cases),execution_errors=0,diagnostic='one dynamic object with five per-resume ceiling schedules; full read and entry traces',raw=str(raw))]
    tables=[('measurements.csv',measurements),('execution.csv',executions),('native.csv',native),('btf-fields.csv',fields),('functions.csv',functions),('allocations.csv',allocations),('attempts.csv',attempts),('code-comparison.csv',comparisons),('diagnostic-layout.csv',layouts),('checkpoints.csv',checkpoints)]
    tables.extend((f'schedule-{v-2000}-cases.csv',rows) for v,rows in by_variant.items())
    for name,rows in tables:
        with (HERE/name).open('w',newline='') as out:
            writer=csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        assert (HERE/name).stat().st_size<=1000000
    print(f'{len(native):,} native cases; {len(cases):,} BPF completions; {sum(int(c["reads"]) for c in cases):,} ordered reads; zero errors')

if __name__=='__main__':main()
