"""Exercise the shared named-link measurement client in real KVM."""
from pathlib import Path
import argparse,gzip,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/named-measure-current.json'
def pack(p,data):p.write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('arm',choices=['native-before','counted','priced','native-after']);a=p.parse_args()
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build']);out=raw/'kvm';out.mkdir(exist_ok=True)
 assert not(out/a.arm).exists(),'retain the first actual attempt'
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from component_run import guest
 names=['function-link','manager.o','v2-f0.o','f10.fields','count-observer.o','count-plan.json','catalog.json','function-measure','plan.json','call-batch','crypto-client','libsodium.so.23','libc.so.6','ld-linux-x86-64.so.2']
 files={n:build/n for n in names}
 prefix='RT_LINK_COUNT_PLAN=/count-plan.json RT_LINK_COUNT_OBJECT=/count-observer.o 'if a.arm=='counted'else''
 mode='native'if a.arm.startswith('native')else'resident'
 launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+prefix+'/function-measure /function-link /catalog.json /manager.o /output '+mode+' /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
 begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
 try:guest(build/'guests',out,Path(s['image']),files,launch,a.arm,timeout_seconds=300,retire_staging=True)
 finally:pack(raw/(a.arm+'-host.json.gz'),dict(elapsed_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin,clock='CLOCK_MONOTONIC_RAW'))
 rc=int(gzip.decompress((out/a.arm/'controller.rc.gz').read_bytes()));print(a.arm,rc,flush=True)
 if rc:raise SystemExit(1)
if __name__=='__main__':main()
