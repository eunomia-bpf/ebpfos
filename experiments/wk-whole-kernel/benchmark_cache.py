#!/usr/bin/env python3
"""Real KVM cache controls; bounded timing, never a whole-image speed claim."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch

from cache import Cache
import run


def main():
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    build=args.build.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    cache=Cache(run.ROOT/'results/wk-cache',out)
    cache.context=dict(image=run.digest(run.image_binary()),btf=run.digest(run.image_btf()))
    run.CACHE=cache
    work=build/'cache-controls';work.mkdir(exist_ok=True)
    source=work/'source.c'
    source.write_text("""__attribute__((noinline)) long wk_cache_good(long n) { return n + 7; }
__attribute__((noinline)) long wk_cache_callee(long n) { return *(volatile long *)n; }
__attribute__((noinline)) long wk_cache_root(long n) { return wk_cache_callee(n); }
""")
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',source,'-o',work/'source.bc'],check=True)
    # Deliberately compile this scalar-pointer negative control directly with
    # LLVM; generic source idioms now repair the old rejection fixture.
    def prepare():
        for index,name in enumerate(['wk_cache_good','wk_cache_root']):
            folder=work/str(index);folder.mkdir(exist_ok=True)
            rc,text=run.cached_command('control/driver',
                [build/'driver','--input',work/'source.bc','--entry',name,
                 '--btf',run.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],
                out/'link'/str(index)/'driver.gz',{'unit':work/'source.bc'},{'unit':folder/'driver.bc'})
            assert not rc,text
            rc,text=run.cached_command('control/codegen',
                ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',folder/'driver.bc','-o',folder/'program.o'],
                out/'link'/str(index)/'codegen.gz',{'unit':folder/'driver.bc'},{'object':folder/'program.o'})
            assert not rc,text
            run.packed(out/'load-objects'/f'{index}.o.gz',(folder/'program.o').read_bytes())
    def rows():
        return {i:dict(id=i,function=name,compiled=True,verification='ready',admitted=False)
                for i,name in enumerate(['wk_cache_good','wk_cache_root'])}
    started=time.monotonic();prepare();first=rows()
    run.verify_all(build,out,list(first),first,1,128)
    cold=time.monotonic()-started
    assert first[0]['admitted'] and first[0]['rc']==0
    assert first[1]['admitted'] and first[1]['rc']!=0 and first[1]['failed_subprogram']=='wk_cache_callee',first[1]
    started=time.monotonic();prepare();second=rows()
    with patch.object(run,'guest',side_effect=AssertionError('unchanged ELF must reuse real KVM records')):
        run.verify_all(build,out,list(second),second,1,128)
    warm=time.monotonic()-started
    assert second[1]['admitted'] and second[1]['rc']!=0
    evidence=dict(scope='two real canonical KVM controls; not whole-image timing',
                  cold_seconds=cold,unchanged_compile_and_verdict_seconds=warm,
                  all_raw_stock_records_reused=True,caller_proof_retained_after_callee_rejection=True,
                  verdicts=second)
    run.packed(out/'cache-control-timing.json.gz',json.dumps(evidence).encode())
    metrics=cache.snapshot(True);cache.close(True)
    print(json.dumps({k:v for k,v in evidence.items() if k!='verdicts'},indent=2))
    print(metrics['operations'])


if __name__=='__main__':main()
