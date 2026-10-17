#!/usr/bin/env python3
"""Extract the actual speculative-address repair and count-only KVM controls."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
from machine_code import instructions
from ondemand_collect import write


def read(path):
    return gzip.decompress(path.read_bytes())


def records(path):
    return list(csv.DictReader(io.StringIO(read(path).decode())))


def report(run, work, image, out):
    out.mkdir(parents=True, exist_ok=True)
    selected = {s: json.loads(read(run/s/'prepare/functions.json.gz'))[0]
                for s in ['before', 'after']}
    name = selected['after']['function']
    assert selected['before']['function'] == name
    summaries, counts, misses, attachments, patches, workload = [], [], [], [], [], []
    blocks = {}
    for arm in ['native', 'compiled', 'failure']:
        root = run/'after-runtime-v2'/arm
        s = json.loads(read(root/'summary.json.gz'))
        assert read(root/'controller.rc.gz').strip() == b'0' and s['errors'] == 0
        assert s['new_timing_samples'] == 0
        assert s['linked_in_place'] == s['rolled_back'] == (0 if arm == 'native' else 1)
        assert all(read(root/(n+'.gz')).strip() == b'tsc' for n in ['clock-before', 'clock-after'])
        summaries.append(dict(arm=arm, **s))
        for r in records(root/'call-counts.csv.gz'):
            counts.append(dict(arm=arm, **r))
        for r in records(root/'sample-misses.csv.gz'):
            assert r['recursion_misses'] == '0'
            misses.append(dict(arm=arm, **r))
        for r in records(root/'sample-attachments.csv.gz'):
            assert r['rc'] == '0'
            attachments.append(dict(arm=arm, **r))
        for r in records(root/'entry-bytes.csv.gz'):
            assert r['matched'] == '1'
            patches.append(dict(arm=arm, **r))
        b = read(root/'workload.log.gz').decode(errors='replace')
        matches = list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n', b, re.S))
        blocks[arm] = [m[3] for m in matches if m[4] == '0']
        assert len(blocks[arm]) == len(matches)
        workload.append(dict(arm=arm, complete_blocks=len(matches),
                             full_cohort_blocks=sum(m[2] == '1' for m in matches),
                             partial_tail_bytes=len(b[matches[-1].end():]) if matches else len(b)))
    assert blocks['native']
    for arm in ['compiled', 'failure']:
        assert all(b == blocks['native'][0] for b in blocks[arm])
    native_calls = sum(int(r['calls']) for r in counts if r['arm'] == 'native')
    compiled_calls = sum(int(r['calls']) for r in counts if r['arm'] == 'compiled')
    assert native_calls > 0 and compiled_calls > 0
    before = run/'before-runtime-v2'
    assert b'Oops:' in read(before/'compiled/kernel.log.gz')
    feedback = json.loads(read(before/'compiled-fault-feedback.json.gz'))
    assert feedback['attributed'] and feedback['recorded']
    assert feedback['failure']['function'] == name
    code, code_counts = [], []
    for stage in ['before', 'after']:
        root = run/(stage+'-runtime-v2')/'compiled'
        for version in ['first', 'second']:
            prefix = root/(name+'-'+version)
            exports = records(Path(str(prefix)+'.exports.csv.gz'))
            jit = read(Path(str(prefix)+'.jit.gz'))
            for e in exports:
                if e['function'] == '__wk_load_component':
                    continue
                body = jit[int(e['jit_offset']):int(e['jit_offset'])+int(e['jit_bytes'])]
                p = work/(stage+'-'+version+'-'+e['function']+'.bin')
                p.write_bytes(body)
                asm = subprocess.check_output(['objdump', '--insn-width=16', '-D', '-b', 'binary', '-m', 'i386:x86-64', str(p)], text=True)
                rows = list(instructions(asm))
                code_counts.append(dict(stage=stage, version=version, function=e['function'],
                                        jit_bytes=len(body), instructions=len(rows)))
                code.extend(dict(stage=stage, version=version, function=e['function'],
                                 offset=hex(a), bytes=b, instruction=i) for a,b,i in rows)
    for n in [name, '__mutex_lock']:
        asm = subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+n,str(image)],text=True)
        rows = list(instructions(asm))
        code_counts.append(dict(stage='original native',version='',function=n,jit_bytes=sum(len(bytes.fromhex(b)) for _,b,_ in rows),instructions=len(rows)))
        if rows:
            base=rows[0][0]
            code.extend(dict(stage='original native',version='',function=n,offset=hex(a-base),bytes=b,instruction=i) for a,b,i in rows)
    guards=[]
    for stage in ['before','after']:
        for line in read(run/stage/'types.log.gz').decode().splitlines():
            if line.startswith('{"checked_null_uses"'):
                j=json.loads(line)
                for r in j['functions']:
                    guards.append(dict(stage=stage,function=r['function'],inserted_checks=r['inserted_checks'],sunk_addresses=r.get('sunk_address_computations',0),proven_nonnull_uses=r['proven_nonnull_uses']))
    assert next(r['inserted_checks']for r in guards if r['stage']=='before'and r['function']==name)==4
    assert next(r['inserted_checks']for r in guards if r['stage']=='after'and r['function']==name)==2
    assert selected['before']['fields'] != selected['after']['fields']
    assert Path(selected['before']['fields']).read_bytes() == Path(selected['after']['fields']).read_bytes()
    canonical=run/'artifacts'/name;canonical.mkdir(parents=True,exist_ok=True)
    for n,p in [('component.o',Path(selected['after']['object'])),('fields.tsv',Path(selected['after']['fields'])),('component-final.bc',Path(selected['after']['object']).with_name('component-final.bc'))]:
        shutil.copyfile(p,canonical/n)
    ready=dict(selected['after'],object=str(canonical/'component.o'),fields=str(canonical/'fields.tsv'))
    (run/'ready-functions.json.gz').write_bytes(gzip.compress(json.dumps([ready]).encode()))
    result=dict(function=name,linked_in_place_scoped=1,native_recorded_entries=native_calls,compiled_recorded_entries=compiled_calls,
                normal_new_timing_samples=0,forced_compiled_entries=sum(int(r['calls'])for r in counts if r['arm']=='failure'),
                before_kernel_fault=1,automatic_fault_attributed=1,final_kernel_faults=0,entry_byte_checks=len(patches),
                complete_native_blocks=len(blocks['native']),complete_compiled_blocks=len(blocks['compiled']),complete_forced_blocks=len(blocks['failure']),
                whole_image_together_credit=0,admission_gain_credit=0)
    for n,rows in [('summary',[result]),('arms',summaries),('calls',counts),('probe-misses',misses),('attachments',attachments),('entry-bytes',patches),('workload',workload),('instructions',code),('code-counts',code_counts),('guards',guards)]:
        write(out/(n+'.csv'),rows)
    print(json.dumps(result))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['run','work','image','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();report(a.run.resolve(),a.work.resolve(),a.image.resolve(),a.out.resolve())
