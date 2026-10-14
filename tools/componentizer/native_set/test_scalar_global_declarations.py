#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Metadata for a complete scalar interface with unread incomplete pointees."""
import argparse, os, subprocess, tempfile
from pathlib import Path

def run(args, env=None):
    p=subprocess.run(list(map(str,args)),env=env,capture_output=True,text=True,timeout=90)
    assert p.returncode==0,p.stdout+p.stderr
    return p.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--baseline',type=Path)
    p.add_argument('--pahole',type=Path,required=True)
    a=p.parse_args()
    tail='struct counters {unsigned count;}; struct record {unsigned flag, words[2]; struct leaf *pointer; void (*callback)(struct leaf *); struct counters counts;};'
    complete='struct leaf {unsigned value;}; '+tail
    partial='struct leaf; '+tail
    cases=[
        ('scalar',partial,'return state.flag;',True),
        ('two_scalars',partial,'return state.flag+state.words[1];',True),
        ('volatile_scalar',partial,'return *(volatile unsigned *)&state.flag;',True),
        ('array',partial,'return state.words[1];',True),
        ('nested',partial,'return state.counts.count;',True),
        ('unused_callback_graph',partial.replace('void (*callback)(struct leaf *)','int (*callback)(struct leaf *)'),'return state.flag;',True),
        ('pointer_load',partial,'return state.pointer!=0;',True),
        ('mixed_pointer',partial,'return state.flag+(state.pointer!=0);',True),
        ('pointer_bits',partial,'return (unsigned long)state.pointer;',False),
        ('pointer_compare',partial,'return state.pointer==other;',False),
        ('pointer_writer',partial,'state.pointer=0; return state.flag;',False),
        ('scalar_writer',partial,'state.flag=index; return state.flag;',False),
        ('escape',partial,'sink(&state); return state.flag;',False),
        ('field_escape',partial,'sink(&state.pointer); return state.flag;',False),
        ('dynamic',partial,'return state.words[index];',False),
        ('atomic',partial,'return __atomic_load_n(&state.flag,__ATOMIC_RELAXED);',False),
        ('partial_width',partial,'return *(unsigned char *)&state.flag;',False),
        ('crossing_fields',partial,'unsigned long x; __builtin_memcpy(&x,&state.flag,sizeof(x)); return x;',False),
        ('wrong_unread_name',partial.replace(' *pointer',' *renamed'),'return state.flag;',False),
        ('wrong_nested_name',partial.replace('unsigned count','unsigned renamed'),'return state.counts.renamed;',False),
        ('wrong_array',partial.replace('words[2]','words[3]'),'return state.flag;',False),
        ('complete_graph_pointer',complete,'return state.pointer!=0;',True),
        ('complete_graph_writer',complete,'state.flag=index; return state.flag;',True),
    ]
    with tempfile.TemporaryDirectory(prefix='scalar-global-declarations-') as tmp:
        w=Path(tmp);(w/'image.c').write_text(complete+'\nstruct record state; int main(void){return 0;}\n')
        run(['clang-18','-g','-O0','-fno-pie','-no-pie',w/'image.c','-o',w/'image'])
        run([a.pahole.resolve(),'-J','--btf_features=var,global_var',w/'image'])
        env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'image')}
        for label,record,body,expected in cases:
            source=w/(label+'.c');source.write_text(record+'\nextern struct record state; extern void sink(void *); extern struct leaf *other; unsigned read_state(unsigned index){'+body+'}\n')
            inp=w/(label+'.bc');run(['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',source,'-o',inp])
            verdict={}
            arms=[('candidate',a.plugin)]
            if a.baseline:arms.insert(0,('baseline',a.baseline))
            for arm,plugin in arms:
                out=w/(label+'-'+arm+'.bc');run(['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-native-global-declarations,verify',inp,'-o',out],env)
                text=run(['llvm-dis-18',out,'-o','-']);symbol=next(x for x in text.splitlines() if x.startswith('@state ='))
                verdict[arm]='!dbg' in symbol;assert 'section ".ksyms"' not in symbol
                run(['llvm-diff-18',inp,out])
                again=w/(label+'-'+arm+'-again.bc');run(['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-native-global-declarations,verify',out,'-o',again],env)
                assert text.splitlines()[1:]==run(['llvm-dis-18',again,'-o','-']).splitlines()[1:]
                if arm=='candidate':
                    bound=w/(label+'-bound.bc');run(['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-native-global-reads,verify',out,'-o',bound],env)
                    imported=next(x for x in run(['llvm-dis-18',bound,'-o','-']).splitlines() if x.startswith('@state ='))
                    assert ('section ".ksyms"' in imported)==(expected and label!='complete_graph_writer'), (label,imported)
            assert verdict['candidate']==expected,(label,verdict)
            if a.baseline:assert verdict['baseline']==label.startswith('complete_graph'),(label,verdict)
            print(label+' PASS '+str(verdict))

if __name__=='__main__':main()
