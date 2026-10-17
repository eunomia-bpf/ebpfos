#!/usr/bin/env python3
"""Attribute unchanged per-CPU registration stops separately from checked links."""
import argparse,csv,ctypes,gzip,json,re
from pathlib import Path

CAUSE='native_binding: existing per-CPU register-store KOperation unavailable in replacement context'

def write(path,rows):
    with path.open('w',newline='')as f:
        q=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');q.writeheader();q.writerows(rows)
    assert path.stat().st_size<=1_000_000

def binding(image,identifier):
    lib=ctypes.CDLL('libbpf.so.1')
    lib.btf__parse_elf.argtypes=[ctypes.c_char_p,ctypes.c_void_p];lib.btf__parse_elf.restype=ctypes.c_void_p
    lib.libbpf_get_error.argtypes=[ctypes.c_void_p];lib.libbpf_get_error.restype=ctypes.c_long
    lib.btf__type_by_id.argtypes=[ctypes.c_void_p,ctypes.c_uint];lib.btf__type_by_id.restype=ctypes.POINTER(ctypes.c_uint)
    lib.btf__name_by_offset.argtypes=[ctypes.c_void_p,ctypes.c_uint];lib.btf__name_by_offset.restype=ctypes.c_char_p
    lib.btf__free.argtypes=[ctypes.c_void_p]
    b=lib.btf__parse_elf(str(image).encode(),None);assert not lib.libbpf_get_error(b)
    try:return lib.btf__name_by_offset(b,lib.btf__type_by_id(b,identifier)[0]).decode()
    finally:lib.btf__free(b)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();a.out.mkdir(exist_ok=True)
    loads=[];subprograms=[];names=['perf_sample_event_took','perf_sched_delayed'];ids=set()
    for arm in ['compiled','failure']:
        for name in names:
            for copy in ['first','second']:
                path=a.raw/'runtime'/arm/(name+'-'+copy+'.verifier.gz');text=gzip.open(path,'rt').read();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert m and int(m[2])==1_000_000
                admitted=name=='perf_sched_delayed'
                if admitted:assert int(m[1])==65 and 'is safe for any args that match its prototype'in text
                else:
                    identifier=int(re.search(r'kfunc btf_id (\d+) is not registered as a KOperation',text)[1]);ids.add(identifier);assert int(m[1])==0
                loads.append(dict(function=name,arm=arm,copy=copy,compiled=1,source_own_admitted=1,entry_own_verdict='admitted'if admitted else'not checked',complete_load_admitted=int(admitted),all_eBPF_closure_complete=0,linked=int(admitted),cause=''if admitted else CAUSE,instruction='',processed=int(m[1]),limit=int(m[2]),source_scope=str(path.parent),raw=str(path)))
                if arm=='compiled'and copy=='first':
                    subprograms.append(dict(function=name,body=name,verdict='admitted'if admitted else'not checked',basis='complete real-body load succeeded'if admitted else'registration refused before body verification',processed=int(m[1])))
                    for number,body in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text):
                        subprograms.append(dict(function=name,body=body,verdict='admitted',basis='explicit verifier safe-body message',processed=''))
    assert len(ids)==1;identifier=next(iter(ids));symbol=binding(a.image,identifier);assert symbol=='bpf_ebpfos_kop_percpu_area_regstore64'
    write(a.out/'runtime-loads.csv',loads);first=[r for r in loads if r['arm']=='compiled'and r['copy']=='first'];write(a.out/'per-function.csv',first);write(a.out/'per-subprogram.csv',subprograms)
    write(a.out/'classes.csv',[dict(cause=CAUSE,functions=1,owner='P/RT'),dict(cause='assembly: inline asm',functions=0,owner='P'),dict(cause='codegen: unimplemented opcode',functions=0,owner='U'),dict(cause='dependency not compiled',functions=0,owner='P/U/V/SC')])
    write(a.out/'blocking-callees.csv',[dict(callee=symbol,functions_blocked=1,compiled_dependency_missing=0,status='existing operation; context registration unavailable',owner='P/RT')])
    write(a.out/'native-binding-refusal.csv',[dict(function='perf_sample_event_took',prior_btf_id=41180,btf_id=identifier,symbol=symbol,prior_processed=0,processed=0,prior_cause=CAUSE,cause=CAUSE,newly_admitted=0,advanced=0,regressed=0,comparison='different composed image; exact source IR unchanged; BTF rebased; same first stop')])
    write(a.out/'runtime-refusals.csv',[dict(function='perf_sample_event_took',cause=CAUSE,owner='P/RT',instruction='',processed=0,stop_subprogram='',source_scope=str(a.raw/'runtime/compiled'))])
    write(a.out/'scope.csv',[dict(function=r['function'],canonical_BusyBox_member=0,scheduler_member=0,source_own_admitted=1,complete_load_admitted=r['complete_load_admitted'],linked=r['linked'],new_distinct_link=0,per_call_cost='unmeasured')for r in first])
    (a.raw/'per-function.csv.gz').write_bytes(gzip.compress((a.out/'per-function.csv').read_bytes(),mtime=0))
    print(json.dumps(dict(compiled=2,source_own_admitted=2,entry_own_admitted=1,entry_not_checked=1,complete_load_admitted=1,all_eBPF_closure_complete=0,scoped_linked=1,new_distinct_links=0,actual_KVM_boots=3)))

if __name__=='__main__':main()
