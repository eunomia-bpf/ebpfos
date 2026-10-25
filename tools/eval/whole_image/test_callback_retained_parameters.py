#!/usr/bin/env python3
"""Replay saved whole-image emitter failures with a paired metadata repair."""
import argparse,gzip,json,re,resource,subprocess,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--before',type=Path,required=True)
    p.add_argument('--after',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();run=args.run.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    identity=json.load(gzip.open(run/'identity.json.gz','rt'))
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import run as runner
    runner.KERNEL_BUILD=Path(identity['kernel_build'])
    environment=runner.environment()
    build=run.parents[1]/'.build/wk-whole-kernel'/run.name.removeprefix('wk-')
    rows={r['function']:r for r in map(json.loads,gzip.open(run/'compilation-only.jsonl.gz','rt'))}
    names=['bpf_mprog_pos_after','bpf_mprog_pos_before','copy_map_value','swiotlb_init_io_tlb_pool','tnum_sbin','vgacon_adjust_height','vgacon_do_font_op']
    commands=[];results=[]
    def command(label,argv,input=None):
        argv=list(map(str,argv));r=subprocess.run(argv,input=input,capture_output=True,env=environment)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress((json.dumps(commands[-1])+'\n').encode()+(r.stdout if argv[0]=='opt-18' and argv[argv.index('-o')+1]!='-' else b'')+r.stderr,mtime=0))
        return r
    for name in names:
        index=str(rows[name]['id']);saved=run/'tnum-debug-readback'/index/'memory-lowering.bc.gz'
        if not saved.exists():
            raise AssertionError(name+': saved prefix unavailable')
        source=gzip.decompress(saved.read_bytes());arm_results={};texts={}
        for arm,plugin in [('before',args.before),('after',args.after)]:
            current=source;stage_rc={}
            for stage,plugins,passes in identity['lowering_stages'][4:]:
                unit=out/(name+'-'+arm+'-'+stage+'.bc')
                argv=['opt-18',*[('-load-pass-plugin='+str(plugin.resolve() if n=='loop-counts' else build/(n+'.so'))) for n in plugins],'-passes='+passes,'-o',str(unit),'-']
                r=command(name+'-'+arm+'-'+stage,argv,current);stage_rc[stage]=r.returncode
                assert r.returncode==0,(name,arm,stage,r.stderr.decode()[-1200:])
                current=unit.read_bytes()
                (out/(unit.name+'.gz')).write_bytes(gzip.compress(current,mtime=0))
            (out/(name+'-'+arm+'.bc.gz')).write_bytes(gzip.compress(current,mtime=0))
            r=command(name+'-'+arm+'-dis',['llvm-dis-18','-o','-','-'],current);assert r.returncode==0
            texts[arm]=r.stdout.decode();(out/(name+'-'+arm+'.ll.gz')).write_bytes(gzip.compress(r.stdout,mtime=0))
            # Compare executable IR using a diagnostic projection only. Actual
            # emission below keeps all debug/BTF and never consumes this projection.
            stripped=command(name+'-'+arm+'-projection',['opt-18','-strip-debug','-passes=verify','-o','-','-'],current);assert stripped.returncode==0
            dis=command(name+'-'+arm+'-projection-dis',['llvm-dis-18','-o','-','-'],stripped.stdout);assert dis.returncode==0
            (out/(name+'-'+arm+'-executable.ll.gz')).write_bytes(gzip.compress(dis.stdout,mtime=0))
            arm_results[arm]=dict(stages=stage_rc,projection=dis.stdout.split(b'\n',1)[1])
            r=command(name+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj','-o','-','-'],current)
            arm_results[arm]['codegen']=r.returncode
            if r.returncode==0:(out/(name+'-'+arm+'.o.gz')).write_bytes(gzip.compress(r.stdout,mtime=0))
        equal=arm_results['before']['projection']==arm_results['after']['projection']
        assert equal,name+': executable projection differs'
        assert all(rc==0 for arm in arm_results.values() for rc in arm['stages'].values())
        assert arm_results['before']['codegen']==-11,(name,arm_results['before']['codegen'])
        assert arm_results['after']['codegen']==0,(name,arm_results['after']['codegen'])
        # Source-root retained formals keep their original name/type/annotation;
        # the candidate adds no second parameter for those existing indices.
        def formals(text):
            definition=re.search(r'^define .*?@'+re.escape(name)+r'\(.*$',text,re.M).group()
            scope=re.search(r'!dbg !([0-9]+)',definition).group(1)
            return re.findall(r'!DILocalVariable\(name: "([^"]+)", arg: ([0-9]+), scope: !'+scope+r',',text)
        before,after=formals(texts['before']),formals(texts['after'])
        assert len(after)<len(before),(name,before,after)
        assert len({index for _,index in after})==len(after),(name,after)
        results.append(dict(function=name,before_rc=arm_results['before']['codegen'],after_rc=arm_results['after']['codegen'],before_formals=len(before),after_formals=len(after),executable_ir_equal=equal,scope='host compiler only; no KVM'))
    assert len(results)==len(names)
    (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands,sort_keys=True).encode(),mtime=0))
    (out/'results.json.gz').write_bytes(gzip.compress(json.dumps(results,sort_keys=True).encode(),mtime=0))
    (out/'test.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    print(json.dumps(results))
if __name__=='__main__':main()
