#!/usr/bin/env python3
"""A differential driver must not hide nonzero writes behind link identity."""
import argparse,ctypes,json,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct record { void *volatile head; word tail; };
void clear_then_link(struct record *p) { p->head=0;p->head=&p->tail; }
void link_then_clear(struct record *p) { p->head=&p->tail;p->head=0; }
void conditional_link(struct record *p,unsigned n) { p->head=0;if(n)p->head=&p->tail; }
word conditional_only(struct record *p,unsigned n) { word old=(word)p->head;if(n)p->head=&p->tail;return old; }
void arbitrary_then_link(struct record *p,word n) { *(volatile word *)&p->head=n;p->head=&p->tail; }
void arbitrary_zero_link(struct record *p,word n) { *(volatile word *)&p->head=n;p->head=0;if(n)p->head=&p->tail; }
void link_then_arbitrary(struct record *p,word n) { p->head=&p->tail;*(volatile word *)&p->head=n; }
void differing_targets(struct record *p,unsigned n) { p->head=&p->head;if(n)p->head=&p->tail; }
void partial_then_link(struct record *p,unsigned n) { *(volatile unsigned *)&p->head=n;p->head=&p->tail; }
'''
def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--driver',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);return r
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']).check_returncode()
    accepted=('clear_then_link','link_then_clear','conditional_link','conditional_only')
    excluded=('arbitrary_then_link','arbitrary_zero_link','link_then_arbitrary','differing_targets','partial_then_link')
    for entry in accepted+excluded:
        r=run(entry,[a.driver.resolve(),'--input',a.out/'source.bc','--entry',entry,'--memory-input','--out',a.out/(entry+'.bc')])
        if entry in excluded:
            assert r.returncode==2 and 'unsupported writer view' in r.stderr and not (a.out/(entry+'.bc')).exists(),entry
            continue
        r.check_returncode()
        run(entry+'-verify',['opt-18','-passes=verify','-disable-output',a.out/(entry+'.bc')]).check_returncode()
        for source,name in [('source',entry+'-original'),(entry,entry+'-cloned')]:
            run(name,['llvm-extract-18','--func='+entry,a.out/(source+'.bc'),'-o',a.out/(name+'.bc')]).check_returncode()
        run(entry+'-unchanged',['llvm-diff-18',a.out/(entry+'-original.bc'),a.out/(entry+'-cloned.bc')]).check_returncode()
    # With no source store on one path, starting the observed slot with
    # arbitrary bits would invalidate the NULL-or-fixed-link observation.
    run('native-domain',[a.driver.resolve(),'--input',a.out/'source.bc','--entry','conditional_only',
        '--memory-input','--native','--out',a.out/'native.bc']).check_returncode()
    run('native-object',['clang-18','-shared','-fPIC',a.out/'native.bc','-o',a.out/'native.so']).check_returncode()
    library=ctypes.CDLL(str((a.out/'native.so').resolve()))
    request=ctypes.c_uint64*6;driver=library.__v_scalar_driver
    driver.argtypes=[ctypes.POINTER(ctypes.c_uint64)];driver.restype=ctypes.c_uint32
    for value in (0,1,17,0xffffffffffffffff):
        data=request(0,value,0xdeadbeef,0,0,0)
        assert driver(data)==0 and data[5]==0,value
    summary=dict(accepted=len(accepted),excluded=len(excluded),original_bodies_unchanged=True,
        null_input_domain_host_checks=4,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
