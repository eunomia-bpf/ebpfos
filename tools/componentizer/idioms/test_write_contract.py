#!/usr/bin/env python3
"""Exercise exact scalar writes and refusal of unsupported closure contracts."""
import argparse
import csv
import subprocess
import resource
import tempfile
from pathlib import Path

PREFIX = 'struct record { unsigned long value, other, items[4]; };\n'
CASES = {
    'scalar': ('r->value=x;', None),
    'partial': ('*(unsigned int *)&r->value=x;', 'write is not an exact scalar BTF field'),
    'span': ('*(__int128 *)r=x;', 'write is not an exact scalar BTF field'),
    'dynamic': ('((unsigned long *)r)[x]=x;', 'write has no exact argument/extent contract'),
    'pointer': ('*(void **)&r->value=r;', 'non-scalar or atomic store needs a separate contract'),
    'atomic': ('__atomic_store_n(&r->value,x,__ATOMIC_RELEASE);', 'non-scalar or atomic store needs a separate contract'),
    'external': ('extern void outside(struct record *); outside(r);', 'closure has an external implementation'),
    'array': ('r->items[2]=x;', None),
}
BUFFER_CASES = {
    'byte_word': ('*(unsigned int *)(r+4)=x;', None, (4,0,1,4)),
    'byte_loop': ('#pragma clang loop unroll(disable)\nfor(unsigned i=0;i<4;i++) *(unsigned int *)(r+4*i)=x;', None, (0,4,4,4)),
    'byte_gaps': ('#pragma clang loop unroll(disable)\nfor(unsigned i=0;i<4;i++) *(unsigned int *)(r+8*i)=x;', None, (0,8,4,4)),
    'unknown_loop': ('for(unsigned long i=0;i<x;i++) r[i]=i;', 'write has no exact argument/extent contract', None),
    'negative': ('r[-1]=x;', 'write has no exact argument/extent contract', None),
    'dynamic_memset': ('__builtin_memset(r,0,x);', 'memory intrinsic needs a constant extent contract', None),
    'stack_copy': ('char local[16]; __builtin_memcpy(local,r,16); asm volatile(""::"r"(local):"memory");', None, (0,0,1,16)),
    'stack_overflow': ('char local[16]; __builtin_memcpy(local,r,17); asm volatile(""::"r"(local):"memory");', 'stack write exceeds allocation', None),
}


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='write-contract-') as directory:
        build = Path(directory)
        reference = build / 'reference.c'
        reference.write_text(PREFIX + 'void write(struct record *r,unsigned long x){r->value=x;}\n'
                             'void write_bytes(unsigned char *r,unsigned long x){r[0]=x;}\n')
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
                field = 'items[2]\t32' if name=='array' else 'value\t0'
                assert '\t'+field+'\t8\t0\t0\t0\t1\n' in (build / 'fields.tsv').read_text()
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
                assert tuple(int(row[key]) for key in ('offset','stride','count','bytes'))==footprint,(name,row)
            print(name,'PASS',flush=True)


if __name__ == '__main__':
    main()
