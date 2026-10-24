#!/usr/bin/env python3
"""Compare outlined reader address arithmetic with native loads on valid objects."""
from pathlib import Path
import argparse,ctypes,json,subprocess,tempfile

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path);args=parser.parse_args()
    here=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix='read-offset-controls-') as temporary:
        out=args.out or Path(temporary);out.mkdir(parents=True,exist_ok=True)
        def command(argv):
            p=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
            if p.returncode:raise RuntimeError(str(argv)+'\n'+p.stdout+p.stderr)
            return p.stdout
        flags=command(['llvm-config-18','--cxxflags','--ldflags','--libs','all']).split()
        command(['clang++-18','-O1',*flags,'-std=c++17',here/'test_read_address_offsets.cpp','-o',out/'transform'])
        ir=['target datalayout = "e-p:64:64-i64:64-n8:16:32:64"',
            '@bytes = global [256 x i8] zeroinitializer, align 16',
            '@other = global i64 0, align 8']
        for bits in [8,16,32,64]:
            for volatile in [False,True]:
                name=f'read_{bits}'+('_volatile' if volatile else '')
                body=f'%v = load '+('volatile ' if volatile else '')+f'i{bits}, ptr %p, align 1\n'
                body+=f'%z = zext i{bits} %v to i64\nret i64 %z' if bits<64 else 'ret i64 %v'
                ir.append(f'define internal i64 @{name}(ptr %p) noinline {{\n{body}\n}}')
        ir.extend(['define internal i64 @read_atomic(ptr %p) { %v = load atomic i64, ptr %p monotonic, align 8\nret i64 %v }',
            'define internal i64 @read_writer(ptr %p) { store i64 0, ptr %p\n%v = load i64, ptr %p\nret i64 %v }',
            'define internal i64 @read_twice(ptr %p) { %v = load volatile i64, ptr %p\n%w = load volatile i64, ptr %p\n%r = add i64 %v, %w\nret i64 %r }'])
        cases=[]
        def add(name,body,reader='read_64',expected=True,argument='i64 %n',position=None):
            ir.append(f'define i64 @{name}({argument}) {{\n{body}\n%r = call i64 @{reader}(ptr %p)\nret i64 %r\n}}')
            cases.append(dict(name=name,expected=expected,position=position,reader=reader))
        prefix='%base = ptrtoint ptr @bytes to i64\n%mid = add i64 %base, 128\n'
        for bits in [8,16,32,64]:
            for volatile in [False,True]:
                name=f'add_{bits}'+('_volatile' if volatile else '')
                add(name,prefix+'%addr = add i64 %mid, %n\n%p = inttoptr i64 %addr to ptr',
                    f'read_{bits}'+('_volatile' if volatile else ''),position='plus')
        add('symmetric',prefix+'%addr = add i64 %n, %mid\n%p = inttoptr i64 %addr to ptr',position='plus')
        add('subtract',prefix+'%addr = sub i64 %mid, %n\n%p = inttoptr i64 %addr to ptr',position='minus')
        add('scaled_i32',prefix+'%addr = inttoptr i64 %mid to ptr\n%p = getelementptr i16, ptr %addr, i32 %n',argument='i32 %n',position='scaled')
        add('field_offset',prefix+'%addr = add i64 %mid, %n\n%ptr = inttoptr i64 %addr to ptr\n%p = getelementptr i8, ptr %ptr, i64 7',position='field')
        add('ordinary_gep','%p = getelementptr [256 x i8], ptr @bytes, i64 0, i64 %n',expected=False)
        add('unknown_base','%p = getelementptr i8, ptr %input, i64 %n',expected=False,argument='ptr %input, i64 %n')
        add('two_bases',prefix+'%second = ptrtoint ptr @other to i64\n%addr = add i64 %mid, %second\n%p = inttoptr i64 %addr to ptr',expected=False)
        add('bound_address',prefix+'%addr = add i64 %mid, %n\n%p = inttoptr i64 %addr to ptr',expected=False)
        add('truncated_base','%base = ptrtoint ptr @bytes to i32\n%wide = zext i32 %base to i64\n%addr = add i64 %wide, %n\n%p = inttoptr i64 %addr to ptr',expected=False)
        add('atomic',prefix+'%addr = add i64 %mid, %n\n%p = inttoptr i64 %addr to ptr','read_atomic',False)
        add('writer',prefix+'%addr = add i64 %mid, %n\n%p = inttoptr i64 %addr to ptr','read_writer',False)
        add('two_reads',prefix+'%addr = add i64 %mid, %n\n%p = inttoptr i64 %addr to ptr','read_twice',False)
        add('constant_offset',prefix+'%p = inttoptr i64 %mid to ptr',expected=False)
        add('convergent',prefix+'%addr = add i64 %mid, %n\n%p = inttoptr i64 %addr to ptr',expected=False)
        ir[-1]=ir[-1].replace('call i64 @read_64(ptr %p)','call i64 @read_64(ptr %p) convergent')
        source='\n'.join(ir)+'\n';(out/'source.ll').write_text(source)
        for arm in ['before','after']:
            changed=int(command([out/'transform',out/'source.ll',out/(arm+'.ll'),arm]))
            assert changed==(12 if arm=='after' else 0),changed
            command(['clang-18','-shared','-fPIC','-O2','-Wno-override-module',out/(arm+'.ll'),'-o',out/(arm+'.so')])
        transformed=(out/'after.ll').read_text()
        for case in cases:
            body=transformed.split('define i64 @'+case['name']+'(',1)[1].split('\n}',1)[0]
            assert ('call i64 @__ebpfos_read_relative_' in body)==case['expected'],case
        libraries=[ctypes.CDLL(str(out/(arm+'.so')))for arm in ['before','after']]
        count=0
        for seed in [0,1,85,170,255]:
            data=bytes(((i*73+seed)^(i>>2))&255 for i in range(256))
            for library in libraries:(ctypes.c_ubyte*256).in_dll(library,'bytes')[:]=data
            for case in cases:
                if case['position'] is None:continue
                bits=int(case['reader'].split('_')[1]);size=bits//8
                for index in range(-32,33):
                    position={'plus':128+index,'minus':128-index,'scaled':128+2*index,'field':135+index}[case['position']]
                    expected=int.from_bytes(data[position:position+size],'little');values=[]
                    for library in libraries:
                        function=getattr(library,case['name']);function.restype=ctypes.c_uint64
                        function.argtypes=[ctypes.c_int32 if case['name']=='scaled_i32' else ctypes.c_int64]
                        values.append(function(index))
                    assert values==[expected,expected],(case,index,values,expected)
                    count+=1
        # Non-integral and 32-bit address spaces cannot use this decomposition.
        for layout in ['e-p:32:32-i64:64','e-p:64:64-ni:1']:
            if 'ni:1' in layout:
                variant='target datalayout = "'+layout+'"\n@bytes = addrspace(1) global [256 x i8] zeroinitializer\n'+ir[3]+'\ndefine i64 @address_space(i64 %n) {\n%base = ptrtoint ptr addrspace(1) @bytes to i64\n%addr = add i64 %base, %n\n%p = inttoptr i64 %addr to ptr\n%r = call i64 @read_8(ptr %p)\nret i64 %r\n}\n'
            else:variant=source.replace('e-p:64:64-i64:64-n8:16:32:64',layout)
            (out/'layout.ll').write_text(variant)
            assert int(command([out/'transform',out/'layout.ll',out/'layout-after.ll','after']))==0
        result=dict(positive_cases=12,excluded_cases=10,excluded_layouts=2,native_differential_cases=count,idempotent=True)
        (out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))

if __name__=='__main__':main()
