#!/usr/bin/env python3
"""Measure whether a stock nonnull tag changes caller proof work in a bound-40 pointer loop."""
import argparse
import gzip
import importlib.util
import json
import re
import tarfile
from pathlib import Path
from extract import extract

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE = Path(__file__).resolve().parent
BOUNDS = [40,40,40]
SHAPES = ['o40','s40','n40']
PAIRS = [(shape,SHAPES[0]) for shape in SHAPES[1:]]
STYLES = ['inline']
DISPATCHES = ['guard']
NAMES = [shape+'_'+dispatch+'_'+style for shape in SHAPES for style in STYLES for dispatch in DISPATCHES]
spec = importlib.util.spec_from_file_location('wk_loop_transport', ROOT/'experiments/wk-whole-kernel/run.py')
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)


def entry_text(disassembly):
    """BPF instruction addresses are decimal slots; relocations are hex byte offsets."""
    instructions, relocations = {}, []
    for line in disassembly.splitlines():
        match = re.match(r'^\s*([0-9]+):\s+((?:[0-9a-f]{2}\s+)+)', line)
        if match:
            start = int(match[1]) * 8
            for offset, byte in enumerate(bytes.fromhex(match[2])):
                assert start + offset not in instructions
                instructions[start + offset] = byte
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match: relocations.append((int(match[1], 16), match[2], match[3]))
    assert sorted(instructions) == list(range(len(instructions)))
    return bytes(instructions[i] for i in range(len(instructions))), relocations



def ops(disassembly, bpf=False):
    if bpf:
        return re.findall(r'^\s*[0-9]+:\s+(?:[0-9a-f]{2}\s+)+\s*(\S.*)$',disassembly,re.M)
    result = []
    for line in disassembly.splitlines():
        match = re.match(r'^[ \t]*[0-9a-f]+:[ \t]+(?:[0-9a-f]{2}[ \t]+)+[ \t]*([a-z][a-z0-9]*)[ \t]*(.*)$', line)
        if match: result.append(match.groups())
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    work=out/'work';work.mkdir()
    wk.packed(out/'parameters.json.gz',json.dumps(dict(shapes=SHAPES,styles=STYLES,dispatches=DISPATCHES,
        requested_lengths=[0,40],oracle_lengths=[0,255],guard='return zero if (records & 255) exceeds bound',visit_bounds=BOUNDS,count_widths=[64]*3,visit_group_widths=[4]*3,remainder_placements=['last']*3,command_ordinal_widths=[None]*3,command_ordinal_signedness=[None]*3,entry_overflow_flags=['-fno-strict-overflow']*3,command_addressing=['pointer']*3,record_dispatch=['global-noinline','static-noinline','global-noinline-nonnull'],record_argument='const volatile Input pointer',patterns=['forward','backward','alternating','random'],walk_seed=0x72616e646f6d0a01,counts=[0,112],distributions=['hot0','hot7'],
        permutation_seed=0x72616e646f6d0701,timing=False)).encode())
    def invoke(argv,name):
        rc,raw=wk.invoke(argv,out/(name+'.gz'))
        if rc: raise RuntimeError(raw)
        return raw
    invoke(['clang-18','--version'],'compiler')
    for name in ['shared.h','globals.bpf.c','bodies.c','entries.c','static-dispatch.h','dispatch.c','bench.cpp','run.py','extract.py']:
        wk.packed(out/(name+'.gz'),(HERE/name).read_bytes())
    modules,native_objects,ir_rows,frontend_rows,texts,elf_rows=[],[],[],[],{},[]
    for style_index,style in enumerate(STYLES):
        module=work/(style+'.bodies.bc');modules.append(module)
        body_flags=[f'-DSTYLE={style_index}',f'-DPREFIX={style}_']
        invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm',*body_flags,
                '-c',HERE / 'bodies.c','-o',module],style+'-body-build')
        invoke(['llvm-dis-18',module,'-o','-'],style+'-body-ir')
        if style=='inline':
            obj=work/(style+'.native.o');native_objects.append(obj)
            invoke(['clang-18','-O2','-g','-DNATIVE','-Ddata=native_data',*body_flags,
                    '-c',HERE / 'bodies.c','-o',obj],style+'-native-build')
        for shape_index,shape in enumerate(SHAPES):
            for dispatch in DISPATCHES:
                mode={'tree':0,'guard':1,'hint':2}[dispatch]
                name=shape+'_'+dispatch+'_'+style
                module=work/(name+'.entry.bc');modules.append(module)
                flags=['-fno-strict-overflow','-fno-jump-tables',f'-DMAX_VISITS={BOUNDS[shape_index]}','-DCOMMAND_POINTER=1','-DVISIT_GROUP=4','-DREMAINDER_LAST=1',f'-DSTATIC_RECORD={int(shape.startswith("s"))}',f'-DMODE={mode}',
                       f'-DPREFIX={style}_',f'-DENTRY={name}_entry',f'-DARG_NONNULL={int(shape.startswith("n"))}',f'-DRECORD_NAME={"nonnull_record" if shape.startswith("n") else "inline_record"}']
                invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm',*flags,
                        '-c',HERE / 'entries.c','-o',module],name+'-entry-build')
                ir=invoke(['llvm-dis-18',module,'-o','-'],name+'-optimized-ir')
                entry_ir=re.search(r'^define [^\n]*@'+re.escape(name+'_entry')+r'\([^\n]*\{\n(.*?)^}',ir,re.M|re.S).group(1)
                weights=re.findall(r'!\{!"branch_weights", ([^}]+)\}',ir)
                ir_rows.append(dict(entry=name,shape=shape,style=style,dispatch=dispatch,
                    switches=len(re.findall(r'^\s*switch ',entry_ir,re.M)),
                    conditional_branches=len(re.findall(r'^\s*br i1 ',entry_ir,re.M)),profile_weights=';'.join(weights)))
                frontend=invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*flags,
                    '-Xclang','-disable-llvm-passes','-S','-emit-llvm',HERE / 'entries.c','-o','-'],name+'-frontend-ir')
                calls=re.findall(r'\bcall[^\n]*@llvm\.expect\.with\.probability[^\n]*',frontend)
                frontend_rows.append(dict(entry=name,expect_calls=len(calls),
                    probability_values=';'.join(re.findall(r'double ([^,)]+)','\n'.join(calls)))))
                obj=work/(name+'.entry.o')
                invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',module,'-o',obj],name+'-codegen')
                dump=invoke(['llvm-objdump-18','-dr','--section=raw_tp/sys_enter',obj],name+'-entry-disassembly')
                if shape.startswith('s'):
                    invoke(['llvm-objdump-18','-dr','--section=.text',obj],'static-dispatch-disassembly')
                texts[name]=entry_text(dump);instructions=ops(dump,True)
                elf_rows.append(dict(entry=name,instructions=len(instructions),slots=len(texts[name][0])//8,
                    conditional_branches=sum(op.startswith('if ') for op in instructions),
                    direct_calls=sum(op.startswith('call ') for op in instructions),
                    call_order=';'.join(re.findall(r'R_BPF_64_32\s+(\S+)',dump))))
                if dispatch=='guard' and style=='inline':
                    obj=work/(name+'.native.o');native_objects.append(obj)
                    invoke(['clang-18','-O2','-g','-DNATIVE','-Ddata=native_data',*flags,
                        '-c',HERE / 'entries.c','-o',obj],name+'-native-build')
    for label,tag,symbol in [('dispatch',0,'inline_record'),('nonnull-dispatch',1,'nonnull_record')]:
        module=work/(label+'.bc');modules.append(module)
        invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-fno-strict-overflow','-fno-jump-tables','-emit-llvm','-DPREFIX=inline_',f'-DARG_NONNULL={tag}',f'-DRECORD_NAME={symbol}',
                '-c',HERE / 'dispatch.c','-o',module],label+'-build')
        invoke(['llvm-dis-18',module,'-o','-'],label+'-optimized-ir')
        invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',module,'-o',work/(label+'.o')],label+'-codegen')
        invoke(['llvm-objdump-18','-dr',work/(label+'.o')],label+'-disassembly')
        obj=work/(label+'.native.o');native_objects.append(obj)
        invoke(['clang-18','-O2','-g','-fno-strict-overflow','-fno-jump-tables','-DNATIVE','-Ddata=native_data','-DPREFIX=inline_',f'-DARG_NONNULL={tag}',f'-DRECORD_NAME={symbol}',
                '-c',HERE / 'dispatch.c','-o',obj],label+'-native-build')
    module=work/'globals.bc';modules.append(module)
    invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm','-c',HERE / 'globals.bpf.c','-o',module],'globals-build')
    invoke(['llvm-link-18',*modules,'-o',work/'combined.bc'],'link')
    invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',work/'combined.bc','-o',work/'work.o'],'bpf-build')
    invoke(['llvm-objdump-18','-dr',work/'work.o'],'bpf-disassembly')
    stack=invoke(['llvm-readobj-18','--stack-sizes',work/'work.o'],'bpf-stack-sizes')
    stack_rows=[dict(name=name,bytes=int(size,16)) for name,size in
                re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-f]+)',stack)]
    invoke(['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
            HERE / 'bench.cpp',*native_objects,wk.CANONICAL/'libbpf-current-cc0b.a',
            '-lelf','-lz','-lzstd','-o',work/'loader'],'harness-build')
    native_functions=[]
    symbols=invoke(['nm','-S','--defined-only','--radix=d',work/'loader'],'native-symbols')
    for line in symbols.splitlines():
        parts=line.split()
        if len(parts)!=4:continue
        address,size,kind,name=parts
        if not re.fullmatch(r'([osn][0-9]+_guard_inline_entry|inline_rec[0-7]|inline_record|nonnull_record|static_record)',name):continue
        dump=invoke(['objdump','-d','--disassemble='+name,work/'loader'],'native-'+name)
        instructions=ops(dump)
        native_functions.append(dict(name=name,address=int(address),bytes=int(size),
            direct_calls=sum(op.startswith('call') and not arg.startswith('*') for op,arg in instructions),
            conditional_branches=sum(op.startswith('j') and not op.startswith('jmp') for op,arg in instructions)))
    wk.packed(out/'loader.gz',(work/'loader').read_bytes())
    wk.packed(out/'load-objects/0.o.gz',(work/'work.o').read_bytes())
    (out/'kvm').mkdir()
    records=wk.guest(work,out,[0],'bpf-loop-record-nonnull-work',1)
    if 0 not in records or records[0]['rc']!=0: raise RuntimeError('missing or failed semantic record')
    with tarfile.open(out/'kvm/bpf-loop-record-nonnull-work.tar.gz','r:gz') as archive:
        contents={m.name.removeprefix('./'):archive.extractfile(m).read() for m in archive if m.isfile()}
    wk.packed(out/'checks.txt.gz',contents['0.libbpf'])
    metadata,verification,jit_rows={},{},[]
    for name in NAMES:
        prefix='0.'+name
        log=contents[prefix+'.verifier'].decode()
        stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                         r'total_states (\d+) peak_states (\d+) mark_read (\d+)',log)
        verification[name]=dict(statistics=[dict(zip(['processed','limit','max_states_per_insn','total_states','peak_states','mark_read'],map(int,v))) for v in stats],
                               safe_globals=re.findall(r"Func#\d+ \('([^']+)'\) is safe",log),
                               rejection_tail='\n'.join(log.splitlines()[-10:]) if prefix+'.meta.json' not in contents else '')
        if prefix+'.meta.json' not in contents:continue
        meta=json.loads(contents[prefix+'.meta.json']);metadata[name]=meta
        for fn in meta['functions']:
            path=work/f'{name}-f{fn["index"]}.bin'
            path.write_bytes(contents[prefix+f'.f{fn["index"]}.bin'])
            dump=invoke(['objdump','-D','-b','binary','-m','i386:x86-64',
                    '--adjust-vma='+str(fn['address']),path],f'{name}-f{fn["index"]}-jit-disassembly')
            if fn['index']==0:
                instructions=ops(dump)
                jit_rows.append(dict(entry=name,bytes=fn['bytes'],
                    conditional_branches=sum(op.startswith('j') and not op.startswith('jmp') for op,arg in instructions),
                    direct_calls=sum(op.startswith('call') and not arg.startswith('*') for op,arg in instructions),
                    pushes=sum(op.startswith('push') for op,arg in instructions),
                    pops=sum(op.startswith('pop') for op,arg in instructions),leaves=sum(op=='leave' for op,arg in instructions)))
    code_rows=[]
    for style in STYLES:
        for dispatch in DISPATCHES:
            for left_shape,right_shape in PAIRS:
                left=left_shape+'_'+dispatch+'_'+style;right=right_shape+'_'+dispatch+'_'+style
                lb,lr=texts[left];rb,rr=texts[right]
                code_rows.append(dict(style=style,dispatch=dispatch,comparison=left_shape+'_minus_'+right_shape,
                    left_text_bytes=len(lb),right_text_bytes=len(rb),equal_unlinked_text=int(lb==rb),
                    left_relocations=len(lr),right_relocations=len(rr),equal_relocations=int(lr==rr)))
    serial=gzip.decompress((out/'kvm/bpf-loop-record-nonnull-work.serial.gz').read_bytes()).decode()
    summary=dict(record=records[0],jit=metadata,verification=verification,ir=ir_rows,frontend=frontend_rows,
        code=code_rows,elf=elf_rows,jit_entries=jit_rows,stack=stack_rows,native_functions=native_functions,
        guest_identity=re.findall(r'Linux \([^)]*\) [^\r\n]+',serial),
        scope='record-pointer arguments in global-noinline versus static-noinline dispatch in bound-40 remainder-last four-visit pointer loops with ordinary and nonnull global contracts; 64-bit captured counts under no-strict-overflow entry flags; untimed native/BPF checks; no Linux-function or WK admission credit')
    summary['record'].pop('libbpf_log',None);summary['record'].pop('verifier_log',None)
    wk.packed(out/'results.json.gz',json.dumps(summary,indent=2).encode())
    with tarfile.open(out/'derived-work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
    checked=extract(out,None)
    print(json.dumps(dict(guest=checked['guest'],checked_batches=checked['checked_batches'])))


if __name__=='__main__':main()
