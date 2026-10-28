from tests.toolchain import WORK, libbpf as fixture_libbpf
#!/usr/bin/env python3
"""Exercise exact scalar writes and refusal of unsupported closure contracts."""
import argparse
import csv
import subprocess
import resource
import tempfile
from pathlib import Path

PREFIX = 'struct record { unsigned long value, other, items[4]; unsigned int word; };\n'
CASES = {
    'scalar': ('r->value=x;', None),
    'partial': ('*(unsigned int *)&r->value=x;', 'write is not an exact scalar BTF field'),
    'span': ('*(__int128 *)((char *)r+4)=x;', 'write is not an exact scalar BTF field'),
    'dynamic': ('((unsigned long *)r)[x]=x;', 'write has no exact argument/extent contract'),
    'pointer': ('*(void **)&r->value=r;', 'non-scalar write needs a separate contract'),
    'atomic': ('__atomic_store_n(&r->value,x,__ATOMIC_RELEASE);', None),
    'atomic_add': ('__atomic_fetch_add(&r->value,x,__ATOMIC_ACQ_REL);', None),
    'atomic_exchange': ('__atomic_exchange_n(&r->value,x,__ATOMIC_SEQ_CST);', None),
    'atomic_compare': ('__atomic_compare_exchange_n(&r->value,&x,7,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);', None),
    'atomic32': ('__atomic_fetch_add(&r->word,x,__ATOMIC_SEQ_CST);', None),
    'atomic_narrow': ('__atomic_store_n((unsigned short *)&r->value,x,__ATOMIC_RELEASE);', 'atomic width needs a separate contract'),
    'atomic_pointer': ('__atomic_exchange_n((void **)&r->value,r,__ATOMIC_SEQ_CST);', 'pointer-derived atomic value needs a separate contract'),
    'external': ('extern void outside(struct record *); outside(r);', 'closure has an external implementation'),
    'array': ('r->items[2]=x;', None),
}
BUFFER_CASES = {
    'byte_word': ('*(unsigned int *)(r+4)=x;', None, (4,0,1,4)),
    'byte_loop': ('#pragma clang loop unroll(disable)\nfor(unsigned i=0;i<4;i++) *(unsigned int *)(r+4*i)=x;', None, (0,4,4,4)),
    'byte_gaps': ('#pragma clang loop unroll(disable)\nfor(unsigned i=0;i<4;i++) *(unsigned int *)(r+8*i)=x;', None, (0,8,4,4)),
    'unknown_loop': ('for(unsigned long i=0;i<x;i++) r[i]=i;', None, ('dynamic','dynamic','dynamic',1)),
    'negative': ('r[-1]=x;', 'write has no exact argument/extent contract', None),
    'dynamic_memset': ('__builtin_memset(r,0,x);', 'memory intrinsic needs a constant extent contract', None),
    'stack_copy': ('char local[16]; __builtin_memcpy(local,r,16); asm volatile(""::"r"(local):"memory");', None, (0,0,1,16)),
    'stack_overflow': ('char local[16]; __builtin_memcpy(local,r,17); asm volatile(""::"r"(local):"memory");', 'stack write exceeds allocation', None),
}
INTEGER_CASES = {
    'word_element': ('unsigned int', 'r[2]=x;', None, (8,0,1,4)),
    'word_gaps': ('unsigned int', '#pragma clang loop unroll(disable)\nfor(unsigned i=0;i<4;i++) r[2*i]=x;', None, (0,8,4,4)),
    'word_memset': ('unsigned int', '__builtin_memset(r+4,0,16);', None, (16,0,1,16)),
    'wide_element': ('unsigned long', 'r[2]=x;', None, (16,0,1,8)),
    'word_unknown': ('unsigned int', 'for(unsigned long i=0;i<x;i++) r[i]=i;', None, ('dynamic','dynamic','dynamic',4)),
    'word_index': ('unsigned long', 'r[x]=x;', None, ('dynamic','dynamic','dynamic',8)),
    'word_advance': ('unsigned long', 'unsigned long *p=r+(x&3);\n#pragma clang loop unroll(disable)\nfor(unsigned long i=0;i<x;++i) {*p=i;++p;}', None, ('dynamic','dynamic','dynamic',8)),
    'word_mixed_root': ('unsigned long', 'unsigned long local[4]={0}; unsigned long *p=x&1?r:local;\n#pragma clang loop unroll(disable)\nfor(unsigned long i=0;i<x;++i) {*p=i;++p;} asm volatile(""::"r"(local):"memory");', 'write has no exact argument/extent contract', None),
    'word_loaded_root': ('unsigned long', 'unsigned long *p=*(unsigned long **)r;\n#pragma clang loop unroll(disable)\nfor(unsigned long i=0;i<x;++i) {*p=i;++p;}', 'write has no exact argument/extent contract', None),
    'word_dynamic_pointer': ('unsigned long', '((void **)r)[x]=r;', 'non-scalar write needs a separate contract', None),
    'word_dynamic_null': ('unsigned long', '((void **)r)[x]=0;', 'non-scalar write needs a separate contract', None),
    'word_erased_address': ('unsigned long', '*(unsigned long *)x=x;', 'write has no exact argument/extent contract', None),
    'word_negative': ('unsigned int', 'r[-1]=x;', 'write has no exact argument/extent contract', None),
    'void_memset': ('void', '__builtin_memset(r,0,16);', 'write is not an exact scalar BTF field', None),
    'void_byte': ('void', '((unsigned char *)r)[3]=x;', None, (3,0,1,1)),
    'void_byte_dynamic': ('void', '((unsigned char *)r)[x]=x;', None, ('dynamic','dynamic','dynamic',1)),
    'void_byte_advance': ('void', 'unsigned char *p=r;\n#pragma clang loop unroll(disable)\nfor(unsigned long i=0;i<x;++i) {*p=i;++p;}', None, ('dynamic','dynamic','dynamic',1)),
    'void_wide_dynamic': ('void', '((unsigned long *)r)[x]=x;', 'write has no exact argument/extent contract', None),
    'void_loaded_byte_root': ('void', 'unsigned char *p=*(unsigned char **)r;p[x]=x;', 'write has no exact argument/extent contract', None),
    'void_erased_byte': ('void', '*(unsigned char *)x=x;', 'write has no exact argument/extent contract', None),
    'void_negative_byte': ('void', '((unsigned char *)r)[-1]=x;', 'write has no exact argument/extent contract', None),
}


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--libbpf', type=Path, default=None)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='write-contract-') as directory:
        build = Path(directory)
        reference = build / 'reference.c'
        reference.write_text(PREFIX + 'void write(struct record *r,unsigned long x){r->value=x;}\n'
                             'void write_bytes(unsigned char *r,unsigned long x){r[0]=x;}\n'
                             'void write_words(unsigned int *r,unsigned long x){r[0]=x;}\n'
                             'void write_longs(unsigned long *r,unsigned long x){r[0]=x;}\n'
                             'void write_pair(unsigned long *r,unsigned long *s,unsigned long x){r[0]=s[0]+x;}\n'
                             'void write_void(void *r,unsigned long x){__builtin_memset(r,0,16);}\n')
        subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', str(reference),
                        '-o', str(build / 'reference.o')], check=True)
        for name, (body, failure) in CASES.items():
            source = build / (name + '.c')
            source.write_text(PREFIX + 'void write(struct record *r,unsigned long x){' + body + '}\n')
            subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', str(source),
                            '-o', str(build / 'input.bc')], check=True)
            result = subprocess.run([str(args.tool.resolve()), '--input', str(build / 'input.bc'),
                '--out', str(build / 'output.bc'), '--report', str(build / 'fields.tsv'),
                '--btf', str(build / 'reference.o')], capture_output=True, text=True)
            if failure:
                assert result.returncode and failure in result.stderr, (name, result)
            else:
                assert result.returncode == 0, result.stderr
                field = 'items[2]\t32' if name=='array' else 'word\t48' if name=='atomic32' else 'value\t0'
                width = 4 if name=='atomic32' else 8
                atomic = int(name.startswith('atomic'))
                assert '\t'+field+'\t'+str(width)+'\t0\t'+str(atomic)+'\t0\t1\t0\t-1\n' in (build / 'fields.tsv').read_text()
                if atomic:
                    # Contract generation must keep the original atomic and
                    # its memory order, rather than rewriting it as a store.
                    before=subprocess.check_output(['llvm-dis-18',str(build/'input.bc'),'-o','-'],text=True)
                    after=subprocess.check_output(['llvm-dis-18',str(build/'output.bc'),'-o','-'],text=True)
                    operations=lambda text:[line.strip().split(', !dbg')[0] for line in text.splitlines()
                        if any(word in line for word in ('store atomic','atomicrmw','cmpxchg'))]
                    assert operations(before)==operations(after),(name,operations(before),operations(after))
            print(name, 'PASS', flush=True)
        for name,(body,failure,footprint) in BUFFER_CASES.items():
            source=build / (name+'.c')
            source.write_text('void write_bytes(unsigned char *r,unsigned long x){\n'+body+'\n}\n')
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',str(source),
                            '-o',str(build/'input.bc')],check=True)
            result=subprocess.run([str(args.tool.resolve()),'--input',str(build/'input.bc'),
                '--out',str(build/'output.bc'),'--report',str(build/'fields.tsv'),
                '--btf',str(build/'reference.o')],capture_output=True,text=True)
            if failure:
                assert result.returncode and failure in result.stderr,(name,result)
            else:
                assert result.returncode==0,(name,result.stderr)
                with (build/'fields.tsv').open() as stream:
                    rows=list(csv.DictReader(stream,delimiter='\t'))
                assert len(rows)==1,(name,rows)
                row=rows[0]
                actual=tuple(row[key] for key in ('offset','stride','count','bytes'))
                expected=tuple(map(str,footprint))
                assert actual==expected,(name,row)
                assert row['type']==('symbolic-bytes' if footprint[0]=='dynamic' else 'stack' if name=='stack_copy' else 'bytes'),(name,row)
                if footprint[0]=='dynamic':
                    before=subprocess.check_output(['llvm-dis-18',str(build/'input.bc'),'-o','-'],text=True)
                    after=subprocess.check_output(['llvm-dis-18',str(build/'output.bc'),'-o','-'],text=True)
                    stores=lambda text:[line.strip().split(', !dbg')[0].split(', !ebpfos.source.write.symbolic')[0]
                        for line in text.splitlines() if line.strip().startswith('store ')]
                    assert stores(before)==stores(after),(name,before,after)
                    assert '!ebpfos.source.write.symbolic' in after,(name,after)
            print(name,'PASS',flush=True)
        for name,(element,body,failure,expected) in INTEGER_CASES.items():
            function={'unsigned int':'write_words','unsigned long':'write_longs','void':'write_void'}[element]
            source=build/(name+'.c')
            source.write_text('void '+function+'('+element+' *r,unsigned long x){\n'+body+'\n}\n')
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',str(source),
                            '-o',str(build/'input.bc')],check=True)
            result=subprocess.run([str(args.tool.resolve()),'--input',str(build/'input.bc'),
                '--out',str(build/'output.bc'),'--report',str(build/'fields.tsv'),
                '--btf',str(build/'reference.o')],capture_output=True,text=True)
            if failure:
                assert result.returncode and failure in result.stderr,(name,result)
            else:
                assert result.returncode==0,(name,result.stderr)
                with (build/'fields.tsv').open() as stream:
                    rows=list(csv.DictReader(stream,delimiter='\t'))
                assert len(rows)==1 and rows[0]['type']==('symbolic-bytes' if expected[0]=='dynamic' else 'bytes'),(name,rows)
                assert tuple(rows[0][key] for key in ('offset','stride','count','bytes'))==tuple(map(str,expected)),(name,rows)
                if expected[0]=='dynamic':
                    before=subprocess.check_output(['llvm-dis-18',str(build/'input.bc'),'-o','-'],text=True)
                    after=subprocess.check_output(['llvm-dis-18',str(build/'output.bc'),'-o','-'],text=True)
                    stores=lambda text:[line.strip().split(', !dbg')[0].split(', !ebpfos.source.write.symbolic')[0]
                        for line in text.splitlines() if line.strip().startswith('store ')]
                    assert stores(before)==stores(after),(name,before,after)
                    assert '!ebpfos.source.write.symbolic' in after,(name,after)
            print(name,'PASS',flush=True)
        for name,ir in (
            ('void_record_projection','%record = type { i64, i8 }\n'
                'define void @write_void(ptr %r,i64 %x) {\n'
                '%p=getelementptr %record,ptr %r,i64 0,i32 1\n'
                'store i8 7,ptr %p,align 1\nret void\n}\n'),
            ('different_argument_roots','define void @write_pair(ptr %r,ptr %s,i64 %x) {\n'
                '%c=icmp eq i64 %x,0\n%p=select i1 %c,ptr %r,ptr %s\n'
                'store i64 %x,ptr %p,align 8\nret void\n}\n'),
            ('cycle_without_argument','define void @write_longs(ptr %r,i64 %x) {\n'
                'entry: br label %loop\nloop:\n%p=phi ptr [null,%entry],[%next,%loop]\n'
                'store i64 %x,ptr %p,align 8\n%next=getelementptr i64,ptr %p,i64 1\n'
                '%c=icmp eq i64 %x,0\nbr i1 %c,label %exit,label %loop\nexit: ret void\n}\n')):
            source=build/(name+'.ll');source.write_text(ir)
            result=subprocess.run([str(args.tool.resolve()),'--input',str(source),
                '--out',str(build/'output.bc'),'--report',str(build/'fields.tsv'),
                '--btf',str(build/'reference.o')],capture_output=True,text=True)
            failure='write is not an exact scalar BTF field' if name=='void_record_projection' else 'write has no exact argument/extent contract'
            assert result.returncode and failure in result.stderr,(name,result)
            print(name,'PASS',flush=True)
        unaligned=build/'unaligned.ll'
        unaligned.write_text('define void @write(ptr %r,i64 %x) {\n'
            'store atomic i64 %x, ptr %r release, align 1\nret void\n}\n')
        result=subprocess.run([str(args.tool.resolve()),'--input',str(unaligned),
            '--out',str(build/'output.bc'),'--report',str(build/'fields.tsv'),
            '--btf',str(build/'reference.o')],capture_output=True,text=True)
        assert result.returncode and 'atomic write lacks natural alignment' in result.stderr
        print('atomic_alignment PASS',flush=True)
        # Source structure copies often become wider integer stores. Describe
        # complete adjacent leaves, but never padding or a partial/pointer leaf.
        aggregate_cases = {
            'coalesced': ('unsigned int a,b;', '__builtin_memcpy(r,&x,8);', [('a',0,4),('b',4,4)]),
            'nested_copy': ('struct { unsigned int a,b; } s[3];', '__builtin_memcpy(r->s+1,&x,8);', [('s[1].a',8,4),('s[1].b',12,4)]),
            'layout_marker': ('char marker[0]; unsigned int a,b;', '__builtin_memcpy(r,&x,8);', [('a',0,4),('b',4,4)]),
            'padding': ('unsigned int a; unsigned long b;', '__builtin_memcpy(r,&x,8);', None),
            'partial_leaf': ('unsigned int a,b;', '__builtin_memcpy((char *)r+1,&x,4);', None),
            'pointer_leaf': ('void *a;', '__builtin_memcpy(r,&x,8);', None),
            'union_leaf': ('union { unsigned long a,b; } u;', '__builtin_memcpy(r,&x,8);', None),
            'bitfields': ('unsigned int a:16,b:16;', '__builtin_memcpy(r,&x,4);', None),
            'atomic_pair': ('unsigned int a,b;', '__atomic_store_n((unsigned long *)r,x,__ATOMIC_RELEASE);', None),
        }
        for name,(members,body,expected) in aggregate_cases.items():
            source=build/(name+'.c')
            source.write_text('struct record {'+members+'};\n'
                'void write(struct record *r,unsigned long x){'+body+'}\n')
            reference=build/'aggregate-reference.c'
            reference.write_text('struct record {'+members+'};\n'
                'void write(struct record *r,unsigned long x){}\n')
            subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',reference,
                '-o',build/'aggregate.o'],check=True)
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,
                '-o',build/'input.bc'],check=True)
            result=subprocess.run([args.tool.resolve(),'--input',build/'input.bc',
                '--out',build/'output.bc','--report',build/'fields.tsv',
                '--btf',build/'aggregate.o'],capture_output=True,text=True)
            if expected is None:
                assert result.returncode and 'write is not an exact scalar BTF field' in result.stderr,(name,result)
            else:
                assert result.returncode==0,(name,result.stderr)
                rows=list(csv.DictReader((build/'fields.tsv').read_text().splitlines(),delimiter='\t'))
                assert [(r['field'],int(r['offset']),int(r['bytes'])) for r in rows]==expected,(name,rows)
                operations=[]
                for path in ('input.bc','output.bc'):
                    ir=subprocess.check_output(['llvm-dis-18',build/path,'-o','-'],text=True)
                    operations.append([line.strip().split(', !dbg')[0] for line in ir.splitlines()
                        if line.lstrip().startswith('store ')])
                assert operations[0]==operations[1],(name,operations)
            print(name,'PASS',flush=True)
        copy=build/'record-copy.ll'
        copy.write_text('declare void @llvm.memcpy.p0.p0.i64(ptr,ptr,i64,i1)\n'
            'define void @write(ptr %r,i64 %x) {\n%local=alloca i64,align 8\n'
            'store i64 %x,ptr %local,align 8\n'
            'call void @llvm.memcpy.p0.p0.i64(ptr align 4 %r,ptr align 8 %local,i64 8,i1 false)\n'
            'ret void\n}\n')
        result=subprocess.run([args.tool.resolve(),'--input',copy,
            '--out',build/'output.bc','--report',build/'fields.tsv',
            '--btf',build/'aggregate.o'],capture_output=True,text=True)
        assert result.returncode==0,result.stderr
        rows=list(csv.DictReader((build/'fields.tsv').read_text().splitlines(),delimiter='\t'))
        assert [(r['field'],r['offset'],r['bytes']) for r in rows if r['type']=='record']==[
            ('a','0','4'),('b','4','4')],rows
        output=subprocess.check_output(['llvm-dis-18',build/'output.bc','-o','-'],text=True)
        assert 'call void @llvm.memcpy.p0.p0.i64(ptr align 4 %r, ptr align 8 %local, i64 8, i1 false)' in output
        print('record_memcpy PASS',flush=True)
        null_cases={
            'null_pointer': ('void *p;','r->p=0;',[('p',0,8,1)]),
            'volatile_null': ('void *p;','*(void *volatile *)&r->p=0;',[('p',0,8,1)]),
            'integer_zero_pointer': ('void *p;','*(unsigned long *)&r->p=0;',[('p',0,8,1)]),
            'mixed_zero': ('void *p; unsigned int a,b;','__builtin_memset(r,0,16);',
                [('p',0,8,1),('a',8,4,0),('b',12,4,0)]),
            'nested_null_array': ('struct { void *p; } s[2];','__builtin_memset(r,0,16);',
                [('s[0].p',0,8,1),('s[1].p',8,8,1)]),
            'nonzero_pointer_bits': ('void *p;','*(unsigned long *)&r->p=1;',None),
            'partial_null_pointer': ('void *p;','__builtin_memset(r,0,4);',None),
            'pointer_memcpy': ('void *p;','__builtin_memcpy(r,&x,8);',None),
            'nonzero_pointer_memset': ('void *p;','__builtin_memset(r,1,8);',None),
            'atomic_pointer_zero': ('void *p;','__atomic_store_n((unsigned long *)r,0,__ATOMIC_RELEASE);',None),
        }
        for name,(members,body,expected) in null_cases.items():
            source=build/(name+'.c')
            source.write_text('struct record {'+members+'};\n'
                'void write(struct record *r,unsigned long x){'+body+'}\n')
            reference=build/'null-reference.c'
            reference.write_text('struct record {'+members+'};\n'
                'void write(struct record *r,unsigned long x){}\n')
            subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',reference,
                '-o',build/'null-reference.o'],check=True)
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,
                '-o',build/'input.bc'],check=True)
            result=subprocess.run([args.tool.resolve(),'--input',build/'input.bc',
                '--out',build/'output.bc','--report',build/'fields.tsv',
                '--btf',build/'null-reference.o'],capture_output=True,text=True)
            if expected is None:
                assert result.returncode and 'write is not an exact scalar BTF field' in result.stderr,(name,result)
            else:
                assert result.returncode==0,(name,result.stderr)
                rows=list(csv.DictReader((build/'fields.tsv').read_text().splitlines(),delimiter='\t'))
                assert [(r['field'],int(r['offset']),int(r['bytes']),int(r['pointer_clear'])) for r in rows]==expected,(name,rows)
                if name=='volatile_null': assert rows[0]['volatile']=='1'
                operations=[]
                for path in ('input.bc','output.bc'):
                    ir=subprocess.check_output(['llvm-dis-18',build/path,'-o','-'],text=True)
                    operations.append([line.strip().split(', !dbg')[0] for line in ir.splitlines()
                        if line.lstrip().startswith('store ') or 'call void @llvm.memset' in line])
                assert operations[0]==operations[1],(name,operations)
            print(name,'PASS',flush=True)
        for name,layout,operation,failure in (
            ('pointer_layout_mismatch','e-p:32:32','store i64 0, ptr %r, align 8',
                'write is not an exact scalar BTF field'),
            ('nondefault_null','e-p:64:64-p1:64:64','store ptr addrspace(1) null, ptr %r, align 8',
                'non-scalar write needs a separate contract')):
            source=build/(name+'.ll')
            source.write_text('target datalayout = "'+layout+'"\n'
                'define void @write(ptr %r,i64 %x) {\n'+operation+'\nret void\n}\n')
            result=subprocess.run([args.tool.resolve(),'--input',source,
                '--out',build/'output.bc','--report',build/'fields.tsv',
                '--btf',build/'null-reference.o'],capture_output=True,text=True)
            assert result.returncode and failure in result.stderr,(name,result)
            print(name,'PASS',flush=True)
        pointer_cases={
            'pointer_parameter': ('void *p;','void','r->p=x;',[('p',1)]),
            'typed_pointer_parameter': ('struct payload *p;','struct payload','r->p=x;',[('p',1)]),
            'nested_pointer_parameter': ('struct { void *p; } s;','void','r->s.p=x;',[('s.p',1)]),
            'mixed_pointer_parameter': ('void *p; unsigned long n;','void','r->p=x; r->n=7;',[('p',1),('n',-1)]),
            'pointer_pointee_mismatch': ('struct other *p;','struct payload','r->p=(struct other *)x;',None),
            'pointer_parameter_offset': ('char *p;','char','r->p=x+1;',None),
            'pointer_from_integer': ('void *p;','integer','r->p=(void *)x;',None),
            'pointer_parameter_bytes': ('void *p;','bytes','*(void **)r=x;',None),
            'pointer_parameter_stack': ('void *p;','void','void *local=x; asm volatile(""::"r"(&local):"memory");',None),
        }
        for name,(members,element,body,expected) in pointer_cases.items():
            prefix='struct payload { int n; }; struct other { int n; }; struct record {'+members+'};\n'
            argument='unsigned long x' if element=='integer' else ('void *x' if element=='bytes' else element+' *x')
            signature='void write('+('unsigned char *r' if element=='bytes' else 'struct record *r')+','+argument+')'
            source=build/(name+'.c'); reference=build/'pointer-reference.c'
            source.write_text(prefix+signature+'{'+body+'}\n')
            reference.write_text(prefix+signature+'{}\n')
            subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',reference,
                '-o',build/'pointer-reference.o'],check=True)
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,
                '-o',build/'input.bc'],check=True)
            result=subprocess.run([args.tool.resolve(),'--input',build/'input.bc',
                '--out',build/'output.bc','--report',build/'fields.tsv',
                '--btf',build/'pointer-reference.o'],capture_output=True,text=True)
            if expected is None:
                assert result.returncode and 'non-scalar write needs a separate contract' in result.stderr,(name,result)
            else:
                assert result.returncode==0,(name,result.stderr)
                rows=list(csv.DictReader((build/'fields.tsv').read_text().splitlines(),delimiter='\t'))
                assert [(r['field'],int(r['pointer_argument'])) for r in rows]==expected,(name,rows)
                operations=[]
                for path in ('input.bc','output.bc'):
                    ir=subprocess.check_output(['llvm-dis-18',build/path,'-o','-'],text=True)
                    operations.append([line.strip().split(', !dbg')[0] for line in ir.splitlines()
                        if line.lstrip().startswith('store ')])
                assert operations[0]==operations[1],(name,operations)
            print(name,'PASS',flush=True)
        oracle=build/'oracle.c'
        oracle.write_text(PREFIX+'void write(struct record *r,unsigned long x){'
            'asm volatile("pause":::"memory"); r->value=x;}\n')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',str(oracle),
            '-o',str(build/'input.bc')],check=True)
        result=subprocess.run([str(args.tool.resolve()),'--oracle-abi','--input',str(build/'input.bc'),
            '--out',str(build/'output.bc'),'--report',str(build/'fields.tsv')],capture_output=True,text=True)
        assert result.returncode==0,result.stderr
        output=subprocess.check_output(['llvm-dis-18',str(build/'output.bc'),'-o','-'],text=True)
        assert 'asm sideeffect "pause"' in output and 'store i64' in output
        assert len((build/'fields.tsv').read_text().splitlines())==1
        print('oracle_original_instruction PASS',flush=True)
        # Read-only arguments select their exact prototype's layout too.
        # Unused parameters do not override an accessed layout.
        # A write in another function cannot silently choose a conflicting tag.
        root=Path(__file__).resolve().parents[3]
        subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror','-I',root/'kernel/tools/lib','-I',WORK/'uapi',
            root/'tools/componentizer/idioms/test_write_fixture_types.c',
            args.libbpf or fixture_libbpf(),'-lelf','-lz','-lzstd',
            '-o',build/'fixture-types'],check=True)
        subprocess.run([build/'fixture-types',build/'duplicate.btf'],check=True)
        for name,error in (('parent',None),('mixed','conflicting source member BTF layouts: record')):
            (build/'member.ll').write_text('define void @'+name+'_clear(ptr %record) {\n'
                ' store ptr null,ptr %record,align 8\n ret void\n}\n')
            result=subprocess.run([args.tool.resolve(),'--input',build/'member.ll',
                '--out',build/'output.bc','--report',build/'fields.tsv',
                '--btf',build/'duplicate.btf','--header',build/'types.h','--type','record'],
                capture_output=True,text=True)
            if error:
                assert result.returncode and error in result.stderr,(name,result)
            else:
                assert result.returncode==0,result.stderr
                assert 'SOURCE_SIZE_record = 16' in (build/'types.h').read_text()
            print('member_layout_'+name,'PASS',flush=True)
        # Aggregate results already have a caller-owned sret buffer in LLVM.
        # Recover its source record, preserve stores and emit the physical ABI.
        for name,members,error in (
            ('aggregate_result','unsigned long a,b,c;',None),
            ('aggregate_result_wrong_size','unsigned long a,b,c,d;',
             'aggregate result layout differs from source BTF'),
            ('aggregate_result_wrong_shape','unsigned int a,b; unsigned long c,d;',
             'aggregate result layout differs from source BTF')):
            source=build/(name+'.c')
            source.write_text('struct returned {'+members+'};\n'
                'struct returned construct(unsigned long value) {'
                'struct returned r={0};r.a=value;r.b=value+1;r.c=value+2;return r;}\n')
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,
                '-o',build/'input.bc'],check=True)
            result=subprocess.run([args.tool.resolve(),'--input',build/'input.bc',
                '--out',build/'output.bc','--report',build/'fields.tsv',
                '--btf',build/'duplicate.btf','--header',build/'types.h','--type','returned'],
                capture_output=True,text=True)
            if error:
                assert result.returncode and error in result.stderr,(name,result)
            else:
                assert result.returncode==0,result.stderr
                rows=list(csv.DictReader((build/'fields.tsv').read_text().splitlines(),delimiter='\t'))
                assert {(r['argument'],r['field'],r['offset'],r['bytes']) for r in rows}=={
                    ('0',field,str(offset),'8') for field,offset in (('a',0),('b',8),('c',16))},rows
                before=subprocess.check_output(['llvm-dis-18',build/'input.bc','-o','-'],text=True)
                after=subprocess.check_output(['llvm-dis-18',build/'output.bc','-o','-'],text=True)
                stores=lambda text:[line.strip().split(', !dbg')[0] for line in text.splitlines()
                    if line.lstrip().startswith('store ')]
                assert stores(before)==stores(after) and 'sret(' not in after
                subprocess.run(['llc-18','-mtriple=bpf','-filetype=obj',build/'output.bc',
                    '-o',build/'aggregate.o'],check=True)
                subprocess.run(['clang-18','-O2','-c',build/'output.bc','-o',build/'aggregate-native.o'],check=True)
                harness=build/'aggregate-check.c'
                harness.write_text('struct returned {unsigned long a,b,c;};\n'
                    'extern void construct(struct returned *,unsigned long);\n'
                    'int main(void) {for(unsigned long i=0;i<512;++i) {'
                    'struct returned r;construct(&r,i);'
                    'if(r.a!=i || r.b!=i+1 || r.c!=i+2)return 1;}return 0;}\n')
                subprocess.run(['clang-18',harness,build/'aggregate-native.o','-o',build/'aggregate-check'],check=True)
                subprocess.run([build/'aggregate-check'],check=True)
            print(name,'PASS',flush=True)
        subprocess.run([build/'fixture-types',build/'missing-function.btf','omit-aggregate-function'],check=True)
        source=build/'aggregate_other.c'
        source.write_text('struct returned {unsigned long a,b,c;};\n'
            'struct record {unsigned long value,other;};\n'
            'struct returned construct_other(unsigned long value,struct record *other) {'
            'other->value=value;struct returned result={value,value+1,value+2};return result;}\n')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',build/'input.bc'],check=True)
        subprocess.run([args.tool.resolve(),'--input',build/'input.bc','--out',build/'output.bc',
            '--report',build/'fields.tsv','--btf',build/'duplicate.btf'],check=True)
        rows=list(csv.DictReader((build/'fields.tsv').read_text().splitlines(),delimiter='\t'))
        assert {(r['argument'],r['type'],r['field']) for r in rows}=={
            ('0','returned',field) for field in ('a','b','c')} | {('2','record','value')},rows
        print('aggregate_shifted_pointer_argument PASS',flush=True)
        for name,kind,error in (
            ('aggregate_missing_function','unsigned long',None),
            ('aggregate_missing_function_signed','long','write has no exact argument/extent contract')):
            source=build/(name+'.c')
            source.write_text('struct returned {'+kind+' a,b,c;};\n'
                'struct returned construct(unsigned long value) {'
                'struct returned r={0};r.a=value;r.b=value+1;r.c=value+2;return r;}\n')
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,
                '-o',build/'input.bc'],check=True)
            result=subprocess.run([args.tool.resolve(),'--input',build/'input.bc',
                '--out',build/'output.bc','--report',build/'fields.tsv',
                '--btf',build/'missing-function.btf'],capture_output=True,text=True)
            if error:
                assert result.returncode and error in result.stderr,(name,result)
            else:
                assert result.returncode==0,result.stderr
                rows=list(csv.DictReader((build/'fields.tsv').read_text().splitlines(),delimiter='\t'))
                assert {r['type'] for r in rows}=={'returned'} and {
                    (r['argument'],r['field'],r['offset'],r['bytes']) for r in rows}=={
                    ('0',field,str(offset),'8') for field,offset in (('a',0),('b',8),('c',16))},rows
            print(name,'PASS',flush=True)
        reader='define void @read(ptr %r) { %p=getelementptr i8,ptr %r,i64 8\n'
        reader+=' %v=load volatile i64,ptr %p,align 8\n ret void\n}\n'
        for name,ir,kind,error in (
            ('readonly_fixture',reader,'record',None),
            ('unused_fixture',reader+'define void @unused(ptr %r) { ret void }','record',None),
            ('typedef_fixture',reader.replace('@read','@alias_read'),'alias_record',None),
            ('conflicting_read_fixture',reader+'define void @conflict(ptr %r) { %v=load volatile i64,ptr %r\nret void }',
                'record','conflicting parameter BTF layouts'),
            ('conflicting_write_fixture','define void @write(ptr %r) { store i64 7,ptr %r\nret void }\n'
                +'define void @conflict(ptr %r) { %v=load volatile i64,ptr %r\nret void }','record','conflicting parameter BTF layouts'),
            ('unknown_fixture','define void @unknown(ptr %r) { ret void }',
                'record','ambiguous source BTF name')):
            source=build/(name+'.ll');source.write_text(ir)
            result=subprocess.run([args.tool.resolve(),'--input',source,'--out',build/'output.bc',
                '--report',build/'fields.tsv','--btf',build/'duplicate.btf',
                '--header',build/'types.h','--type',kind],capture_output=True,text=True)
            if error:
                assert result.returncode and error in result.stderr,(name,result)
            else:
                assert result.returncode==0,(name,result.stderr)
                assert 'SOURCE_SIZE_'+kind+' = 16' in (build/'types.h').read_text()
                assert len((build/'fields.tsv').read_text().splitlines())==1
                after=subprocess.check_output(['llvm-dis-18',build/'output.bc','-o','-'],text=True)
                assert 'bpf_rdonly_cast' not in after and 'llvm.' not in after
                assert 'load volatile i64' in after
            print(name,'PASS',flush=True)
