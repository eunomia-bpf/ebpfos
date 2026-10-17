#!/usr/bin/env python3
"""Extract code, physical pointer signatures, failure stage and historical controls."""
import argparse
import csv
import gzip
import json
import re
import subprocess
import tarfile
from pathlib import Path
from run import ops, SHAPES, RECORDS


def compiled(text):
    instructions, encoded, relocations = {}, {}, []
    for line in text.splitlines():
        match = re.match(r'^\s*([0-9]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$', line)
        if match:
            slot = int(match[1])
            instructions[slot] = re.sub(r' <[^<>\s]+>$', '', match[3])
            encoded[slot] = bytes.fromhex(match[2])
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match:relocations.append((int(match[1], 16), match[2], match[3]))
    return instructions, b''.join(encoded[slot] for slot in sorted(encoded)), relocations


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--csv-dir',type=Path,required=True)
    args=parser.parse_args()
    root=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());here=Path(__file__).resolve().parent
    out=args.out.resolve()
    read=lambda stem:gzip.decompress((out/(stem+'.gz')).read_bytes()).decode()
    def table(name,rows,fields=None):
        with (args.csv_dir/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
    report=json.loads(read('results.json'))
    stacks={v['name']:v['bytes'] for v in report['stack']}
    native={v['name']:v for v in report['native_functions']}
    jit={f['name']:(entry,f) for entry,meta in report['jit'].items() for f in meta['functions']}
    rows=[]
    for shape in SHAPES:
        entry=shape+'_guard_inline'
        for name,stem,role in [(entry+'_entry',entry+'-entry-disassembly','entry'),
                               (RECORDS[shape],shape+'-dispatch-disassembly','static-dispatch')]:
            instructions,text,relocs=compiled(read(stem))
            stack=[op for op in instructions.values() if 'r10' in op]
            owner,fn=jit.get(name,(None,None))
            jops=ops(read(owner+'-f'+str(fn['index'])+'-jit-disassembly')) if fn else []
            nops=ops(read('native-'+name))
            ir=read(entry+'-optimized-ir')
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
                native_bytes=native[name]['bytes'],native_conditional_branches=native[name]['conditional_branches'],
                native_direct_calls=native[name]['direct_calls'],
                native_tail_transfers_to_recurrences=sum(op.startswith('j') and re.search(r'<inline_rec[0-7]>',arg) is not None for op,arg in nops),
                ir_switches=len(re.findall(r'^\s*switch ',ir,re.M)),
                ir_conditional_branches=len(re.findall(r'^\s*br i1 ',ir,re.M))))
    table('dispatch-code.csv',rows)
    comparisons=[]
    for a,b in zip(SHAPES[1:],SHAPES):
        for role,left,right in [('entry',a+'_guard_inline-entry-disassembly',b+'_guard_inline-entry-disassembly'),
                                ('dispatch',a+'-dispatch-disassembly',b+'-dispatch-disassembly')]:
            _,lt,lr=compiled(read(left));_,rt,rr=compiled(read(right))
            comparisons.append(dict(role=role,left=left,right=right,left_bytes=len(lt),right_bytes=len(rt),
                equal_instruction_bytes=int(lt==rt),equal_relocations=int(lr==rr),
                differing_byte_offsets=';'.join(str(i) for i in range(max(len(lt),len(rt))) if lt[i:i+1]!=rt[i:i+1])))
    table('linkage-code.csv',comparisons)
    binary=Path('/tmp/px2-record-static-eleventh-group-btf-functions')
    command=['clang++-18','-O2','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),
             str(here/'btf-functions.cpp'),str(root.parent/'canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'),
             '-lelf','-lz','-lzstd','-o',str(binary)]
    built=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (out/'btf-functions-build.gz').write_bytes(gzip.compress((json.dumps(dict(argv=command,rc=built.returncode))+'\n').encode()+built.stdout))
    if built.returncode:raise RuntimeError(built.stdout.decode())
    extracted=subprocess.run([str(binary),str(out/'work/work.o')],capture_output=True,check=True)
    (out/'btf-functions.csv.gz').write_bytes(gzip.compress(extracted.stdout))
    (args.csv_dir/'btf-functions.csv').write_bytes(extracted.stdout)
    btf_rows={r['name']:r for r in csv.DictReader(extracted.stdout.decode().splitlines())}
    signatures=[]
    for shape in SHAPES:
        name=RECORDS[shape];ir=read(shape+'_guard_inline-optimized-ir')
        definition=re.search(r'^define [^\n]*@'+re.escape(name)+r'\(([^\n]*)\)[^\n]*$',ir,re.M)
        params=definition[1]
        signatures.append(dict(name=name,optimized_ir_arg_count=0 if not params else len(params.split(',')),
            optimized_ir_definition=definition[0],btf_arg_count=int(btf_rows[name]['arg_count']),
            btf_arg0_kind=int(btf_rows[name]['arg0_kind']),btf_arg0_tags=btf_rows[name]['arg0_decl_tags']))
    table('optimized-signature.csv',signatures)
    with tarfile.open(out/'kvm/bpf-loop-record-static-eleventh-group.tar.gz') as archive:
        logs={m.name.removeprefix('./'):archive.extractfile(m).read().decode()
              for m in archive if m.isfile() and m.name.endswith('.verifier')}
    selected,scope=[],[]
    for shape in SHAPES:
        entry=shape+'_guard_inline';symbol=RECORDS[shape]
        log=logs['0.'+entry+'.verifier'];lines=log.splitlines()
        if entry not in report['jit']:
            # Retain the opening diagnostics, final instructions, and all work-limit diagnostics.
            for number,line in enumerate(lines,1):
                if number>8 and number<=len(lines)-24 and 'BPF program is too large' not in line:continue
                match=re.match(r'^(\d+):',line)
                selected.append(dict(entry=entry,selection='opening-and-terminal-failure',line_number=number,
                    slot=int(match[1]) if match else '',text=line))
        scope.append(dict(entry=entry,admitted=int(entry in report['jit']),static_symbol=symbol,
            log_bytes=len(log.encode()),log_lines=len(lines),
            retained_static_independent_validation_messages=len(re.findall(r'Validating '+re.escape(symbol)+r'\(\)',log)),
            invalid_memory_messages=';'.join(re.findall(r"R\d+ invalid mem access '[^']+'",log)),
            work_limit_messages=len(re.findall(r'BPF program is too large. Processed 1000001 insn',log))))
    table('failure-trace.csv',selected,['entry','selection','line_number','slot','text'])
    table('log-scope.csv',scope)
    previous=root/'results/proto-bpf-loop-record-pointer-argument-20261010'
    old=json.loads(gzip.decompress((previous/'results.json.gz').read_bytes()))
    old_name='s40_guard_inline'
    _,pt,pr=compiled(gzip.decompress((previous/(old_name+'-entry-disassembly.gz')).read_bytes()).decode())
    _,dt,dr=compiled(gzip.decompress((previous/'static-dispatch-disassembly.gz').read_bytes()).decode())
    controls=[]
    for shape in SHAPES:
        name=shape+'_guard_inline';_,ct,cr=compiled(read(name+'-entry-disassembly'))
        _,ht,hr=compiled(read(shape+'-dispatch-disassembly'))
        controls.append(dict(entry=name,prior_entry=old_name,prior_raw=str(previous.relative_to(root)),
            current_admitted=int(name in report['jit']),prior_admitted=int(old_name in old['jit']),
            current_text_bytes=len(ct),prior_text_bytes=len(pt),equal_entry_relocations=int(cr==pr),
            differing_byte_offsets=';'.join(str(i) for i in range(max(len(ct),len(pt))) if ct[i:i+1]!=pt[i:i+1]),
            equal_dispatch_bytes=int(ht==dt),equal_dispatch_relocations=int(hr==dr),
            prior_processed=old['verification'][old_name]['statistics'][-1]['processed'],
            current_processed=report['verification'][name]['statistics'][-1]['processed']))
    table('control.csv',controls)
    parse_native=lambda text:{tuple(line.split()[1:6]):tuple(line.split()[6:])
        for line in text.splitlines() if line.startswith('nativecheck ')}
    prior_native=parse_native(gzip.decompress((previous/'checks.txt.gz').read_bytes()).decode())
    current_native=parse_native(read('checks.txt'));semantics=[]
    for shape in SHAPES:
        observed={k:v for k,v in current_native.items() if k[0]=='shape='+shape and int(k[3].split('=')[1])<=40}
        expected={('shape='+shape,*k[1:]):v for k,v in prior_native.items() if k[0]=='shape=s40'}
        assert observed==expected
        semantics.append(dict(shape=shape,prior_shape='s40',prior_raw=str(previous.relative_to(root)),
            common_domain_max=40,native_cases=len(observed),new_only_cases=16*(int(shape[1:])-40),
            equal_common_domain_results_and_unchanged_flags=int(observed==expected)))
    table('native-control.csv',semantics)
    adjacent=[]
    for bound in [40,41,42,43,44]:
        owner=previous if bound==40 else out;measured=old if bound==40 else report
        entry='s'+str(bound)+'_guard_inline';stats=measured['verification'][entry]['statistics'][-1]
        meta=measured['jit'].get(entry,{})
        adjacent.append(dict(bound=bound,entry=entry,raw=str(owner.relative_to(root)),admitted=int(entry in measured['jit']),
            **stats,translated_slots=meta.get('translated_slots',''),jit_bytes=meta.get('jit_bytes','')))
    table('adjacent.csv',adjacent)
    for name in ['inspect-linkage.py','btf-functions.cpp']:
        (out/(name+'.gz')).write_bytes(gzip.compress((here/name).read_bytes()))
    total=sum(x.stat().st_size for x in args.csv_dir.glob('*.csv'));assert total<=1000000
    print(json.dumps(dict(code_rows=len(rows),failure_rows=len(selected),total_csv_bytes=total)))

if __name__=='__main__':main()
