#!/usr/bin/env python3
"""Compare ordinary compiler/JIT output and BTF linkage for static/global record dispatch."""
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
    out=args.out.resolve()
    read=lambda stem:gzip.decompress((out/(stem+'.gz')).read_bytes()).decode()
    report=json.loads(read('results.json'))
    stacks={v['name']:v['bytes'] for v in report['stack']}
    native={v['name']:v for v in report['native_functions']}
    jit={f['name']:(entry,f) for entry,meta in report['jit'].items() for f in meta['functions']}
    rows=[]
    fixtures=[(shape+'_guard_inline_entry',shape+'_guard_inline-entry-disassembly',
               'nonnull-entry' if shape.startswith('n') else 'scalar-entry') for shape in ['o33','n33','o34','n34','o35','n35']]
    fixtures += [('inline_record','dispatch-disassembly','scalar-dispatch'),
                 ('nonnull_record','nonnull-dispatch-disassembly','nonnull-dispatch')]
    for name,stem,role in fixtures:
        instructions,text,relocs=compiled(read(stem))
        stack=[op for op in instructions.values() if 'r10' in op]
        owner,fn=jit.get(name,(None,None))
        if fn:
            jops=ops(read(owner+'-f'+str(fn['index'])+'-jit-disassembly'))
        else:jops=[]
        nops=ops(read('native-'+name))
        ir=read('dispatch-optimized-ir' if role=='scalar-dispatch' else 'nonnull-dispatch-optimized-ir' if role=='nonnull-dispatch' else name.removesuffix('_entry')+'-optimized-ir')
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
    previous=root/'results/proto-bpf-loop-record-nonnull-work-20261010'
    comparisons=[]
    for left,right in [('n33_guard_inline-entry-disassembly', 'o33_guard_inline-entry-disassembly'), ('n34_guard_inline-entry-disassembly', 'o34_guard_inline-entry-disassembly'), ('n35_guard_inline-entry-disassembly', 'o35_guard_inline-entry-disassembly'), ('n34_guard_inline-entry-disassembly', 'n33_guard_inline-entry-disassembly'), ('n35_guard_inline-entry-disassembly', 'n34_guard_inline-entry-disassembly'), ('o34_guard_inline-entry-disassembly', 'o33_guard_inline-entry-disassembly'), ('o35_guard_inline-entry-disassembly', 'o34_guard_inline-entry-disassembly')]:
        _,lt,lr=compiled(read(left));_,rt,rr=compiled(read(right))
        normalized=lambda reloc:[(offset,kind,'record-dispatch' if symbol in ['.text','inline_record','nonnull_record'] else symbol) for offset,kind,symbol in reloc]
        comparisons.append(dict(left=left,right=right,left_bytes=len(lt),right_bytes=len(rt),
            equal_instruction_bytes=int(lt==rt),equal_relocations=int(lr==rr),
            equal_relocations_after_record_symbol_normalization=int(normalized(lr)==normalized(rr)),
            differing_byte_offsets=';'.join(str(i) for i in range(max(len(lt),len(rt))) if lt[i:i+1]!=rt[i:i+1])))
    for filename,values in [('dispatch-code.csv',rows),('linkage-code.csv',comparisons)]:
        with (args.csv_dir/filename).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(values[0]) if values else ['entry','selection','line_number','slot','text'],lineterminator='\n');writer.writeheader();writer.writerows(values)
    # Read the fixture's own BTF through libbpf; no canonical BTF is copied.
    binary=Path('/tmp/px2-record-remainder-boundary-btf-functions')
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
    btf_source=(root/'kernel/kernel/bpf/btf.c').read_text()
    start=btf_source.index('\t\tif (is_global) { /* generic user data pointer */')
    end=btf_source.index('\nskip_pointer:',start)
    (out/'stock-pointer-contract-source.gz').write_bytes(gzip.compress(('kernel/kernel/bpf/btf.c\n'+btf_source[start:end]).encode()))
    start=verifier.index('static int btf_check_func_arg_match(')
    end=verifier.index('\nstatic ',start+1)
    setup_start=verifier.index('\t\tfor (i = BPF_REG_1; i <= sub->arg_cnt; i++)',verifier.index('static int do_check_common'))
    setup_end=verifier.index('\n\t} else {',setup_start)
    (out/'stock-pointer-validation-source.gz').write_bytes(gzip.compress(('kernel/kernel/bpf/verifier.c\n'+verifier[start:end]+'\n'+verifier[setup_start:setup_end]).encode()))
    with tarfile.open(out/'kvm/bpf-loop-record-pointer-remainder-boundary.tar.gz') as archive:
        logs={m.name.removeprefix('./'):archive.extractfile(m).read().decode()
              for m in archive if m.isfile() and m.name.endswith('.verifier')}
    selected,scope=[],[]
    for shape in ['o33','n33','o34','n34','o35','n35']:
        entry=shape+'_guard_inline';symbol='nonnull_record' if shape.startswith('n') else 'inline_record'
        log=logs['0.'+entry+'.verifier'];lines=log.splitlines()
        if entry not in report['jit']:
            for slot in [10,23,35,38,65,66,79,80,94,95,109,110]:
                match=next(((i+1,line) for i,line in enumerate(lines) if line.startswith(str(slot)+':')),None)
                if match:
                    number,line=match
                    selected.append(dict(entry=entry,selection='first-slot-occurrence',line_number=number,slot=slot,text=line))
            for number,line in enumerate(lines[-5:],len(lines)-4):
                selected.append(dict(entry=entry,selection='last-five-lines',line_number=number,slot='',text=line))
        scope.append(dict(entry=entry,admitted=int(entry in report['jit']),global_symbol=symbol,log_bytes=len(log.encode()),
            retained_caller_assumption_messages=len(re.findall(r"Func#\d+ \('"+re.escape(symbol)+r"'\) is global and assumed valid",log)),
            retained_dispatch_validation_messages=len(re.findall(r'Validating '+re.escape(symbol)+r'\(\)',log)),
            invalid_memory_messages=';'.join(re.findall(r"R\d+ invalid mem access '[^']+'",log)),
            work_limit_messages=len(re.findall(r'BPF program is too large. Processed 1000001 insn',log))))
    controls=[]
    for shape in ['o33','n33','o34','n34','o35','n35']:
        prior=root/('results/proto-bpf-loop-record-nonnull-work-20261010' if shape.startswith('n')
                   else 'results/proto-bpf-loop-four-static-dispatch-20261010')
        old_shape='n40' if shape.startswith('n') else 'o40'
        name=shape+'_guard_inline';old_name=old_shape+'_guard_inline'
        _,ct,cr=compiled(read(name+'-entry-disassembly'))
        _,pt,pr=compiled(gzip.decompress((prior/(old_name+'-entry-disassembly.gz')).read_bytes()).decode())
        old=json.loads(gzip.decompress((prior/'results.json.gz').read_bytes()))
        controls.append(dict(entry=name,prior_entry=old_name,prior_raw=str(prior.relative_to(root)),
            current_admitted=int(name in report['jit']),prior_admitted=int(old_name in old['jit']),
            current_text_bytes=len(ct),prior_text_bytes=len(pt),equal_entry_relocations=int(cr==pr),
            differing_byte_offsets=';'.join(str(i) for i in range(max(len(ct),len(pt))) if ct[i:i+1]!=pt[i:i+1]),
            prior_processed=old['verification'][old_name]['statistics'][-1]['processed'],
            current_processed=report['verification'][name]['statistics'][-1]['processed']))
    parse_native=lambda text:{tuple(line.split()[1:6]):tuple(line.split()[6:])
        for line in text.splitlines() if line.startswith('nativecheck ')}
    prior_native=parse_native(gzip.decompress((previous/'checks.txt.gz').read_bytes()).decode())
    current_native=parse_native(read('checks.txt'))
    semantics=[]
    for shape,old_shape in [('o33', 'o40'), ('n33', 'n40'), ('o34', 'o40'), ('n34', 'n40'), ('o35', 'o40'), ('n35', 'n40')]:
        observed={k:v for k,v in current_native.items() if k[0]=='shape='+shape}
        expected={('shape='+shape,*k[1:]):v for k,v in prior_native.items()
                  if k[0]=='shape='+old_shape and int(k[3].split('=')[1])<=int(shape[1:])}
        assert observed==expected
        semantics.append(dict(shape=shape,prior_shape=old_shape,prior_raw=str(previous.relative_to(root)),
            native_cases=len(observed),equal_domain_results_and_unchanged_flags=int(observed==expected)))
    for filename,values in [('failure-trace.csv',selected),('log-scope.csv',scope),('native-control.csv',semantics),('control.csv',controls)]:
        with (args.csv_dir/filename).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(values[0]) if values else ['entry','selection','line_number','slot','text'],lineterminator='\n');writer.writeheader();writer.writerows(values)
    (out/'pointer-diagnostics.json.gz').write_bytes(gzip.compress(json.dumps(dict(trace=selected,scope=scope,native_control=semantics,controls=controls),indent=2).encode()))
    btf_rows={row['name']:row for row in csv.DictReader(extracted.stdout.decode().splitlines())}
    signatures=[]
    for name,stem in [('inline_record','dispatch-optimized-ir'),('nonnull_record','nonnull-dispatch-optimized-ir')]:
        ir=read(stem)
        definition=re.search(r'^define [^\n]*@'+re.escape(name)+r'\(([^\n]*)\)[^\n]*$',ir,re.M)
        params=definition[1]
        signatures.append(dict(name=name,optimized_ir_arg_count=0 if not params else len(params.split(',')),
            optimized_ir_definition=definition[0],btf_arg_count=int(btf_rows[name]['arg_count']),
            btf_arg0_kind=int(btf_rows[name]['arg0_kind']),btf_arg0_tags=btf_rows[name]['arg0_decl_tags']))
    with (args.csv_dir/'optimized-signature.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(signatures[0]),lineterminator='\n');writer.writeheader();writer.writerows(signatures)
    (out/'signatures.json.gz').write_bytes(gzip.compress(json.dumps(signatures,indent=2).encode()))
    # Adjacent measured bounds include the preceding report's retained KVM output.
    adjacent=root/'results/proto-bpf-loop-record-pointer-smaller-bounds-20261010'
    before=json.loads(gzip.decompress((adjacent/'results.json.gz').read_bytes()))
    boundary=[]
    for bound in range(32,37):
        owner,measured=(adjacent,before) if bound in [32,36] else (out,report)
        for interface in ['o','n']:
            entry=interface+str(bound)+'_guard_inline'
            stats=measured['verification'][entry]['statistics'][-1]
            meta=measured['jit'].get(entry,{})
            reference=interface+'32_guard_inline'
            _,actual,relocs=compiled(gzip.decompress((owner/(entry+'-entry-disassembly.gz')).read_bytes()).decode())
            _,baseline,base_relocs=compiled(gzip.decompress((adjacent/(reference+'-entry-disassembly.gz')).read_bytes()).decode())
            boundary.append(dict(bound=bound,entry=entry,raw=str(owner.relative_to(root)),
                admitted=int(entry in measured['jit']),**stats,
                translated_slots=meta.get('translated_slots',''),jit_bytes=meta.get('jit_bytes',''),
                equal_relocations_to_bound32=int(relocs==base_relocs),
                differing_byte_offsets_to_bound32=';'.join(str(i) for i in range(max(len(actual),len(baseline))) if actual[i:i+1]!=baseline[i:i+1])))
    with (args.csv_dir/'boundary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(boundary[0]),lineterminator='\n');writer.writeheader();writer.writerows(boundary)
    (out/'boundary-summary.json.gz').write_bytes(gzip.compress(json.dumps(boundary,indent=2).encode()))
    for name in ['inspect-linkage.py','btf-functions.cpp']:
        (out/(name+'.gz')).write_bytes(gzip.compress((here/name).read_bytes()))
    (out/'dispatch-code.json.gz').write_bytes(gzip.compress(json.dumps(dict(code=rows,comparisons=comparisons),indent=2).encode()))
    total=sum(x.stat().st_size for x in args.csv_dir.glob('*.csv'))
    assert total<=1000000
    print(json.dumps(dict(code_rows=len(rows),boundary_rows=len(boundary),total_csv_bytes=total)))

if __name__=='__main__':main()
