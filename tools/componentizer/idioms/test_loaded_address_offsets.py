"""Check scalar displacements independently from loaded address origins."""

import argparse

import json

from pathlib import Path

import re

import subprocess

SOURCE = r'''
typedef unsigned long word;
struct cell { word bits; word other; };
extern const word *lookup(word);
#define READ(name, offset) word name(const struct cell *p, unsigned n) {word bits=p->bits;if(bits&1)return *(const unsigned short *)((bits&~7UL)+(offset));return (word)lookup(bits>>3);}
READ(unsigned_offset,n)
word signed_offset(const struct cell *p,int n){word bits=p->bits;if(bits&1)return *(const unsigned short *)((bits&~7UL)+(long)n);return (word)lookup(bits>>3);}
READ(inferred_offset,n)
READ(inferred_direct,0)
READ(inferred_nullable,0)
READ(inferred_extra_tag,0)
READ(explicit_trusted,0)
READ(special_byval,0)
word untrusted(const struct cell *p __attribute__((btf_decl_tag("arg:untrusted")))){word bits=p->bits;if(bits&1)return *(const unsigned short *)(bits&~7UL);return (word)lookup(bits>>3);}
word wide_offset(const struct cell *p,word n){word bits=p->bits;if(bits&1)return *(const unsigned short *)((bits&~7UL)+n);return (word)lookup(bits>>3);}
READ(constant_offset,2)
word writer(const struct cell *p,unsigned n){word *q=(word *)(p->bits+n);*q=7;return *q;}
extern word unknown(const word *);
word escape(const struct cell *p,unsigned n){return unknown((word *)(p->bits+n));}
extern word unknown_word(void);
word unknown_origin(const struct cell *p,unsigned n){return *(const word *)(p->bits+unknown_word()+n);}
word masked_offset(const struct cell *p,unsigned n){word bits=p->bits;if(bits&1)return *(const unsigned short *)((bits&0xfffffff8UL)+n);return (word)lookup(bits>>3);}
struct pointer_cell {const word *pointer;};
word narrow_pointer(const struct pointer_cell *p,unsigned n){return *(const word *)((word)(unsigned)(word)p->pointer+n);}
word narrow_load(const struct cell *p,unsigned n){return *(const word *)((word)*(const unsigned *)&p->bits+n);}
word atomic(const struct cell *p,unsigned n){return *(const word *)(__atomic_load_n(&p->bits,__ATOMIC_ACQUIRE)+n);}
word partial(const struct cell *p,unsigned n){return *(const word *)(*(const word *)((const char *)p+1)+n);}
word explicit_context(const struct cell *p __attribute__((btf_decl_tag("arg:ctx"))),unsigned n){return *(const word *)(p->bits+n);}
struct owned {word bits __attribute__((btf_decl_tag("ref:owned")));};
word owned(const struct owned *p,unsigned n){return *(const word *)(p->bits+n);}
union mixed {word bits;const word *pointer;};
word union_cell(const union mixed *p,unsigned n){return *(const word *)(p->bits+n);}
word pointer_offset(const struct cell *p,const void *q){return *(const word *)(p->bits+(word)(unsigned)(word)q);}
word qualified_parent(const struct cell __attribute__((address_space(1))) *q,unsigned n){const struct cell *p=(const struct cell *)q;return *(const word *)(p->bits+n);}
word address_word_offset(const struct cell *p,word n){return *(const word *)(p->bits+n);}
'''

commands = []

def run(label, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
    commands.append(dict(argv=argv, rc=result.returncode))
    (args.out/'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()
    return result.stdout

positive = {'unsigned_offset','signed_offset','inferred_offset','inferred_direct','inferred_nullable','untrusted','masked_offset'}

existing = {'wide_offset','constant_offset'}

counts = {}


def main():
    global args, arm, body, count, counts, executable, expected, flags, header, ir, line, name, output, parser, plugin, repeated, root, summary
    parser = argparse.ArgumentParser()
    for name in ['before-root', 'after-root', 'before-plugin', 'after-plugin', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-delete-null-pointer-checks',
        '-emit-llvm', '-c', args.out/'source.c', '-o', args.out/'source.bc'])
    flags = subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'], text=True).split()
    for arm, root, plugin in [('before',args.before_root,args.before_plugin),('after',args.after_root,args.after_plugin)]:
        header = root/'tools/componentizer/idioms/loaded_word_reads.h'
        executable = args.out/(arm+'-proof')
        run(arm+'-build', ['clang++-18','-O1',*flags,'-std=c++17',
            '-I/workspaces/repository/kernel/tools/lib', '-DLOADED_WORD_HEADER="'+str(header)+'"',
            Path(__file__).with_suffix('.cpp'),'-o',executable])
        output = run(arm+'-proof', [executable,args.out/'source.bc',args.out/(arm+'-source.bc')])
        counts[arm] = {name:int(count) for name,count in (line.split('\t') for line in output.splitlines())}
        expected = existing | (positive if arm=='after' else set())
        assert {name for name,count in counts[arm].items() if count} == expected, (arm,counts[arm])
        run(arm+'-pass', ['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-read-chains,verify',
            args.out/(arm+'-source.bc'),'-o',args.out/(arm+'.bc')])
        ir = run(arm+'-ir',['llvm-dis-18',args.out/(arm+'.bc'),'-o','-'])
        for name in counts[arm]:
            body = re.search(r'^define[^\n]*@'+name+r'\(.*?^}',ir,re.M|re.S).group()
            assert ('call i64 @__ebpfos_read_16_' in body) == (name in expected), (arm,name,body)
        run(arm+'-repeat',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-read-chains,verify',
            args.out/(arm+'.bc'),'-o',args.out/(arm+'-twice.bc')])
        repeated = run(arm+'-repeat-ir',['llvm-dis-18',args.out/(arm+'-twice.bc'),'-o','-'])
        for name in counts[arm]:
            body = lambda text: re.search(r'^define[^\n]*@'+name+r'\(.*?^}',text,re.M|re.S).group()
            assert body(ir) == body(repeated), (arm,name)
    summary = dict(new_positive=len(positive), existing=len(existing), excluded=len(counts['after'])-len(positive|existing), idempotent=True)
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary))
