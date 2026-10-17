#!/usr/bin/env python3
"""Inspect four-visit outlined loops at the tenth-to-eleventh-group boundary."""
import argparse
import csv
import gzip
import json
import re
import subprocess
import tarfile
from pathlib import Path
from run import ops

def compiled(text):
    instructions, encoded, relocations = {}, {}, []
    for line in text.splitlines():
        match = re.match(r'^\s*([0-9]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$', line)
        if match:
            slot = int(match[1])
            instructions[slot] = re.sub(r' <[^<>\s]+>$', '', match[3])
            encoded[slot] = bytes.fromhex(match[2])
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match:
            relocations.append((int(match[1], 16), match[2], match[3]))
    return instructions, b''.join(encoded[slot] for slot in sorted(encoded)), relocations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--csv-dir',type=Path,required=True)
    args=parser.parse_args()
    root=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
    here=Path(__file__).resolve().parent
    out=args.out
    read=lambda stem:gzip.decompress((out/(stem+'.gz')).read_bytes()).decode()
    report=json.loads(read('results.json'))
    stacks={v['name']:v['bytes'] for v in report['stack']}
    native={v['name']:v for v in report['native_functions']}
    jit={f['name']:(entry,f) for entry,meta in report['jit'].items() for f in meta['functions']}
    rows=[]
    inspected=[(shape+'_guard_inline_entry',shape+'_guard_inline-entry-disassembly',
                'global-entry' if shape.startswith('o') else 'static-entry') for shape in ['o43','s43','o44','s44']]
    inspected += [('inline_record','dispatch-disassembly','global-dispatch'),
                  ('s43_record','s43-dispatch-disassembly','static-dispatch'),
                  ('s44_record','s44-dispatch-disassembly','static-dispatch')]
    for name,stem,role in inspected:
        instructions,text,relocs=compiled(read(stem))
        stack=[op for op in instructions.values() if 'r10' in op]
        owner,fn=jit.get(name,(None,None))
        if fn:
            jops=ops(read(owner+'-f'+str(fn['index'])+'-jit-disassembly'))
        else:jops=[]
        nops=ops(read('native-'+name))
        ir=read('dispatch-optimized-ir' if role=='global-dispatch' else name.split('_')[0]+'_guard_inline-optimized-ir' if role=='static-dispatch' else name.removesuffix('_entry')+'-optimized-ir')
        ir=re.search(r'^define [^\n]*@'+re.escape(name)+r'\([^\n]*\{\n(.*?)^}',ir,re.M|re.S).group(1)
        rows.append(dict(name=name,role=role,elf_bytes=len(text),elf_slots=len(text)//8,
            elf_instructions=len(instructions),elf_conditional_branches=sum(op.startswith('if ') for op in instructions.values()),
            elf_direct_calls=sum(op.startswith('call ') for op in instructions.values()),
            elf_call_targets=';'.join(symbol for _,kind,symbol in relocs if kind=='R_BPF_64_32'),
            frame_bytes=stacks[name],static_stack_loads=sum(op.startswith('r') for op in stack),
            static_stack_stores=sum(op.startswith('*') for op in stack),
            jit_bytes=fn['bytes'] if fn else '',
            jit_conditional_branches=sum(op.startswith('j') and not op.startswith('jmp') for op,arg in jops) if fn else '',
            jit_direct_calls=sum(op.startswith('call') and not arg.startswith('*') for op,arg in jops) if fn else '',
            jit_pushes=sum(op.startswith('push') for op,arg in jops) if fn else '',
            jit_pops=sum(op.startswith('pop') for op,arg in jops) if fn else '',
            jit_leaves=sum(op=='leave' for op,arg in jops) if fn else '',
            native_bytes=native[name]['bytes'],native_conditional_branches=native[name]['conditional_branches'],
            native_direct_calls=native[name]['direct_calls'],
            native_tail_transfers_to_recurrences=sum(op.startswith('j') and re.search(r'<inline_rec[0-7]>',arg) is not None for op,arg in nops),
            ir_switches=len(re.findall(r'^\s*switch ',ir,re.M)),
            ir_conditional_branches=len(re.findall(r'^\s*br i1 ',ir,re.M))))
    previous=root/'results/proto-bpf-loop-four-static-dispatch-20261010'
    controls=[]
    for shape in ['o43','s43','o44','s44']:
        stem=shape+'_guard_inline-entry-disassembly'
        prior_name=shape[0]+'40_guard_inline'
        _,current_text,current_relocs=compiled(read(stem))
        _,prior_text,prior_relocs=compiled(gzip.decompress((previous/(prior_name+'-entry-disassembly.gz')).read_bytes()).decode())
        controls.append(dict(entry=shape+'_guard_inline',prior_entry=prior_name,prior_raw=str(previous.relative_to(root)),
            equal_unlinked_text=int(current_text==prior_text),equal_relocations=int(current_relocs==prior_relocs),
            differing_byte_offsets=';'.join(str(i) for i in range(max(len(current_text),len(prior_text))) if current_text[i:i+1]!=prior_text[i:i+1])))
    comparisons=[]
    for left,right in [('s43_guard_inline-entry-disassembly','o43_guard_inline-entry-disassembly'),
                       ('s44_guard_inline-entry-disassembly','o44_guard_inline-entry-disassembly'),
                       ('s43-dispatch-disassembly','dispatch-disassembly'),
                       ('s44-dispatch-disassembly','dispatch-disassembly')]:
        _,lt,lr=compiled(read(left));_,rt,rr=compiled(read(right))
        normalized=lambda reloc:[(offset,kind,'record-dispatch' if symbol in ['.text','inline_record'] else symbol) for offset,kind,symbol in reloc]
        comparisons.append(dict(left=left,right=right,left_bytes=len(lt),right_bytes=len(rt),
            equal_instruction_bytes=int(lt==rt),equal_relocations=int(lr==rr),
            equal_relocations_after_record_symbol_normalization=int(normalized(lr)==normalized(rr)),
            differing_byte_offsets=';'.join(str(i) for i in range(max(len(lt),len(rt))) if lt[i:i+1]!=rt[i:i+1])))
    series=[]
    for path in [previous,out]:
        loads=json.loads(gzip.decompress((path/'audit.json.gz').read_bytes()))['loads']
        for row in loads:
            series.append(dict(raw=str(previous.relative_to(root)) if path==previous else str(out),
                **{key:row[key] for key in ['entry','max_visits','record_dispatch','rc','processed','limit','max_states_per_insn','total_states','peak_states','mark_read','translated_slots','jit_bytes','entry_jit_bytes']}))
    deltas=[]
    by_entry={row['entry']:row for row in series}
    for kind in ['global-noinline','static-noinline']:
        prefix='o' if kind=='global-noinline' else 's'
        for left,right in [(43,40),(44,43)]:
            a=by_entry[prefix+str(left)+'_guard_inline'];b=by_entry[prefix+str(right)+'_guard_inline']
            deltas.append(dict(dispatch=kind,comparison=str(left)+'_minus_'+str(right),left_rc=a['rc'],right_rc=b['rc'],
                **{key+'_delta':int(a[key])-int(b[key]) for key in ['processed','total_states','peak_states','max_states_per_insn']}))
    traces=[]
    with tarfile.open(out/'kvm/bpf-loop-four-eleventh-group.tar.gz') as t:
        archive={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
    for shape in ['o43','s43','o44','s44']:
        name=shape+'_guard_inline';log=archive['0.'+name+'.verifier'].decode()
        traces.append(dict(entry=name,log_bytes=len(log.encode()),detailed_states=int(any(re.match(r'^\d+: \([0-9a-f]+\)',line) for line in log.splitlines())),
            first_count_guard=next((line for line in log.splitlines() if line.startswith('10: (')),''),
            first_group_shift=next((line for line in log.splitlines() if line.startswith('23: (')),''),
            first_group_decrement=next((line for line in log.splitlines() if line.startswith('36: (')),''),
            first_group_continuation=next((line for line in log.splitlines() if line.startswith('39: (')),''),
            tail='\n'.join(log.splitlines()[-10:])))
    for filename,values in [('dispatch-code.csv',rows),('control.csv',controls),('linkage-code.csv',comparisons),('bound-series.csv',series),('bound-delta.csv',deltas),('traces.csv',traces)]:
        with (args.csv_dir/filename).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(values[0]),lineterminator='\n');writer.writeheader();writer.writerows(values)
    # Read the fixture's own BTF through libbpf; no canonical BTF is copied.
    binary=Path('/tmp/px2-eleventh-group-btf-functions')
    command=['clang++-18','-O2','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),
        str(here/'btf-functions.cpp'),str(root.parent/'canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'),
        '-lelf','-lz','-lzstd','-o',str(binary)]
    built=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (out/'btf-functions-build.gz').write_bytes(gzip.compress((json.dumps(dict(argv=command,rc=built.returncode))+'\n').encode()+built.stdout))
    if built.returncode:raise RuntimeError(built.stdout.decode())
    extracted=subprocess.run([str(binary),str(out/'work/work.o')],capture_output=True,check=True)
    (out/'btf-functions.csv.gz').write_bytes(gzip.compress(extracted.stdout))
    (args.csv_dir/'btf-functions.csv').write_bytes(extracted.stdout)
    # Preserve the stock source explanation; successful level-one logs discard earlier subprogram traces.
    verifier=(root/'kernel/kernel/bpf/verifier.c').read_text()
    call=verifier[verifier.index('\tif (bpf_subprog_is_global(env, subprog)) {',verifier.index('err = btf_check_subprog_call')):]
    call=call[:call.index('\n\t\tif (env->subprog_info[subprog].might_throw)')]
    start=verifier.index('/* Lazily verify all global functions based on their BTF')
    end=verifier.index('static int do_check_main',start)
    (out/'stock-global-verification-source.gz').write_bytes(gzip.compress(('kernel/kernel/bpf/verifier.c\n'+call+'\n'+verifier[verifier.index('static int do_check_common'):start]+verifier[start:end]).encode()))
    for name in ['inspect-linkage.py','btf-functions.cpp']:
        (out/(name+'.gz')).write_bytes(gzip.compress((here/name).read_bytes()))
    (out/'dispatch-code.json.gz').write_bytes(gzip.compress(json.dumps(dict(code=rows,controls=controls,comparisons=comparisons,series=series,deltas=deltas,traces=traces),indent=2).encode()))
    total=sum(x.stat().st_size for x in args.csv_dir.glob('*.csv'))
    assert total<=1000000
    print(json.dumps(dict(code=rows,controls=controls,total_csv_bytes=total)))

if __name__=='__main__':main()
