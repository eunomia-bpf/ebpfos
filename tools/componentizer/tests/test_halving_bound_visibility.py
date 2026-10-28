"""A proved geometric guard must survive into later loop analysis."""

from pathlib import Path

import argparse,subprocess,json,re

def run(label,cmd):
 cmd=list(map(str,cmd));result=subprocess.run(cmd,capture_output=True,text=True);(a.out/(label+'.log')).write_text(result.stdout+result.stderr);result.check_returncode();return result.stdout

source='target datalayout="e-p:64:64-i64:64-n32:64"\n'

results={}

def body(ir,name):return re.search(r'^define [^\n]*@'+name+r'\(.*?^}',ir,re.M|re.S).group(0)

controls=[]

summary=dict(geometric_bounds_visible=len(controls),unrelated_body_unchanged=True,scope='host IR controls; no execution credit')


def main():
    global a, after, arm, before, bits, key, name, normalize, p, plugin, results, source
    p=argparse.ArgumentParser(__doc__)
    for key in ['after','out']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for bits in [8,16,32,64]:
     source+=f'''define i64 @halve_{bits}(i{bits} %input) mustprogress nosync {{
    entry: br label %loop
    loop:
     %n=phi i{bits} [%input,%entry],[%next,%loop]
     %visits=phi i64 [0,%entry],[%visited,%loop]
     %next=lshr i{bits} %n,1
     %visited=add i64 %visits,1
     %done=icmp ult i{bits} %n,2
     br i1 %done,label %exit,label %loop, !llvm.loop !0
    exit: ret i64 %visited
    }}
    '''
    source+='''declare i64 @llvm.ctpop.i64(i64)
define i64 @unrelated(i64 %input) mustprogress nosync {
entry: br label %loop
loop:
 %n=phi i64 [%input,%entry],[%next,%loop]
 %next=and i64 %n,255
 %bits=call i64 @llvm.ctpop.i64(i64 %next)
 %done=icmp eq i64 %bits,0
 br i1 %done,label %exit,label %loop, !llvm.loop !0
exit: ret i64 %bits
}
!0=distinct !{!0,!1}
!1=!{!"llvm.loop.mustprogress"}
'''
    (a.out/'source.ll').write_text(source)
    for arm,plugin in [('before',a.after),('after',a.after)]:
     results[arm]=run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes='+('function(ebpfos-exact-loop-counts),' if arm=='after' else '')+'ebpfos-bounded-loop-callbacks,verify','-S',a.out/'source.ll','-o','-'])
    for bits in [8,16,32,64]:
     name='halve_'+str(bits);before=body(results['before'],name);after=body(results['after'],name)
     assert 'bpf_iter_num_new'not in after,(name,'proved bound still lost')
     assert 'lshr'in after and 'halving.iteration'in after,name
     controls.append(name)
    normalize=lambda x:re.sub(r'!\d+|#\d+','ID',x)
    assert normalize(body(results['before'],'unrelated'))==normalize(body(results['after'],'unrelated'))
    summary['geometric_bounds_visible']=len(controls)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary))
