#!/usr/bin/env python3
"""Host controls: output effects do not turn nominal objects into byte buffers."""
import argparse
import json
import os
from pathlib import Path
import subprocess

SOURCE = r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct scalar { word value; };
struct holder { word prefix; struct node node; struct scalar scalar; };
#ifdef NATIVE_IMAGE
struct holder real_holder = { .prefix=1 };
struct bpf_subprog_arg_info { word has_btf_offset, btf_offset; };
struct bpf_subprog_arg_info vocabulary;
#endif
void nominal_output(struct node *p) { p->value=7; }
void scalar_output(struct scalar *p) { p->value=7; }
word read_write(struct node *p) { return ++p->value; }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    for key in ('driver','baseline','out'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));r=subprocess.run(argv,env=env,capture_output=True,text=True)
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        r.check_returncode();return r.stdout
    source=a.out/'source.c';source.write_text(SOURCE)
    run('source',['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',source,'-o',a.out/'source.bc'])
    run('image',['clang-18','-O2','-g','-DNATIVE_IMAGE','-target','bpf','-c',source,'-o',a.out/'image.o'])
    env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'image.o').resolve())}
    results=[]
    for entry in ('nominal_output','scalar_output','read_write'):
        outputs={};logs={}
        for arm,driver in [('baseline',a.baseline),('candidate',a.driver)]:
            label=entry+'-'+arm;output=a.out/(label+'.bc');outputs[arm]=output
            logs[arm]=run(label,[driver,'--input',a.out/'source.bc','--entry',entry,
                '--btf',a.out/'image.o','--out',output],env)
            run(label+'-verify',['opt-18','-passes=verify',output,'-disable-output'])
        run(entry+'-body',['llvm-diff-18',outputs['baseline'],outputs['candidate'],entry])
        if entry=='nominal_output':
            assert 'native_storage_input\t0\treal_holder\t' in logs['candidate']
            assert 'native_storage_input' not in logs['baseline']
        else:
            run(entry+'-unchanged',['llvm-diff-18',outputs['baseline'],outputs['candidate']])
        results.append(dict(function=entry,original_body_unchanged=True,
                            caller_changed=entry=='nominal_output'))
    # An existing source allocation cannot be replaced by a same-name native
    # allocation. The initial diagnostic hit this exclusion; keep the control.
    run('owned-source',['clang-18','-O2','-g','-DNATIVE_IMAGE','-target','bpf',
        '-emit-llvm','-c',source,'-o',a.out/'owned.bc'])
    outputs={}
    for arm,driver in [('baseline',a.baseline),('candidate',a.driver)]:
        label='owned-'+arm;outputs[arm]=a.out/(label+'.bc')
        log=run(label,[driver,'--input',a.out/'owned.bc','--entry','nominal_output',
            '--btf',a.out/'image.o','--out',outputs[arm]],env)
        assert 'native_storage_input' not in log
    run('owned-unchanged',['llvm-diff-18',outputs['baseline'],outputs['candidate']])
    results.append(dict(function='owned allocation',original_body_unchanged=True,
                        caller_changed=False))
    (a.out/'summary.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results))

if __name__=='__main__':
    main()
