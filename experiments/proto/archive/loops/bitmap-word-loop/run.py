#!/usr/bin/env python3
"""Six selected bitmap-body load controls; never execute their entries."""
import argparse,base64,csv,gzip,io,json,os,shlex,shutil,subprocess,tarfile,time
from pathlib import Path

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / "tools"))
from kvm_guest import GuestProcess
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,b):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))

def invoke(out,args,name):
    args=list(map(str,args));p=subprocess.run(args,capture_output=True)
    packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
    return p.stdout

def guest(out,w,ids=(0,1,2,3,4,5),execute=None,objects=None,label="",image=None):
    prefix=label+"-" if label else ""
    objects=objects or w
    fs=w/'guest/fs';fs.mkdir(parents=True)
    for name in ['bin','dev','proc','objects','output']:(fs/name).mkdir()
    for src,dst in [(Path('/bin/busybox'),fs/'bin/busybox'),(execute or w/'loader',fs/'loader')]:
        shutil.copyfile(src,dst);dst.chmod(0o755)
    for i in ids:shutil.copyfile(objects/f'{i}.o',fs/'objects'/f'{i}.o')
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox uname -a
for i in IDS; do
 LOADCMD
done
echo PROTO_RESULTS_BEGIN
/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64
echo PROTO_RESULTS_END
echo PROTO_COMPLETE
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
'''.replace('IDS',' '.join(map(str,ids))).replace('LOADCMD', '/loader /objects/$i.o > /output/$i.csv 2> /output/$i.libbpf; echo $? > /output/$i.rc' if execute else '/loader /objects/$i.o /output/$i > /output/$i.libbpf 2>&1'));(fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,capture_output=True,check=True)
    packed(out/(prefix+'cpio.log.gz'),cpio.stderr);packed(w/'guest/initramfs.gz',cpio.stdout)
    args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','1','-m','4096','-kernel',str(image or CANONICAL/'image.bzImage'),'-initrd',str(w/'guest/initramfs.gz'),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
    packed(out/(prefix+'qemu-command.json.gz'),json.dumps(args).encode())
    serial=w/'guest/serial.log'
    with serial.open('wb') as stream:
        p=GuestProcess(args,stdout=stream,stderr=subprocess.STDOUT, timeout=1200);start=time.monotonic()
        try:
            while p.poll() is None and time.monotonic()-start < 1200:
                with serial.open('rb') as reader:
                    reader.seek(max(0,serial.stat().st_size-8192));tail=reader.read()
                if b'PROTO_COMPLETE' in tail:break
                time.sleep(.5)
        finally:
            p.shutdown()
    raw=serial.read_bytes();packed(out/(prefix+'serial.log.gz'),raw)
    if b'PROTO_COMPLETE' not in raw:raise RuntimeError('KVM transport incomplete')
    data=base64.b64decode(b''.join(raw.split(b'PROTO_RESULTS_BEGIN',1)[1].split(b'PROTO_RESULTS_END',1)[0].split()),validate=True)
    (out/(prefix+'guest-output.tar.gz')).write_bytes(data)
    # Decode every member, keeping the compressed archive as primary evidence.
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
        return {m.name.removeprefix('./'):archive.extractfile(m).read() for m in archive if m.isfile()}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    out=args.out.resolve();out.mkdir();w=out/'work';w.mkdir()
    prior=ROOT/'results/wk-20261011T002309Z/units/15270.bc.gz'
    original=gzip.open(prior,'rb').read()
    packed(out/'input-unit.bc.gz',original);(w/'input-unit.bc').write_bytes(original)
    packed(out/'input.json.gz',json.dumps(dict(unit=str(prior),function='_find_next_bit',prepared_id=15270)).encode())
    with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as stream:
        row=next(json.loads(line) for line in stream if json.loads(line)['function']=='_find_next_bit')
    packed(out/'wk-row.json.gz',json.dumps(row).encode())
    for n in ['run.py','shape.cpp','unfold.cpp','load.cpp','btf.cpp']:packed(out/(n+'.gz'),(HERE/n).read_bytes())
    driver=ROOT/'.build/wk-whole-kernel/20261011T002309Z/driver'
    packed(out/'driver.gz',driver.read_bytes())
    invoke(out,[driver,'--input',w/'input-unit.bc','--entry','_find_next_bit','--btf',CANONICAL/'vmlinux.btf','--out',w/'input.bc'],'driver')
    packed(out/'input-driver.bc.gz',(w/'input.bc').read_bytes())
    invoke(out,['clang++-18','--version'],'compiler')
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','analysis','transformutils'],text=True))
    invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
    invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'unfold.cpp','-o',w/'unfold'],'unfold-build')
    invoke(out,['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'load.cpp',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'loader'],'loader-build')
    variants=[('global','unbounded'),('global','bits0to512'),('static','unbounded'),('static','bits0to512'),('static','bits0to512'),('static','bits0to512')]
    for i,(linkage,bound) in enumerate(variants):
        bc=w/f'{i}.bc'
        invoke(out,[w/'shape',w/'input.bc',linkage,bound,bc],f'{i}-shape')
        if i in [4,5]:
            changed=w/'changed.bc'
            if i==4:
                invoke(out,['opt-18','-passes=function(loop-simplify,lcssa,loop(indvars)),verify',bc,'-o',changed],'4-indvars')
            else:
                invoke(out,[w/'unfold',bc,'_find_next_bit','8',changed],'5-unfold')
            shutil.move(changed,bc)
        packed(out/f'{i}.bc.gz',bc.read_bytes())
        invoke(out,['opt-18','-passes=verify',bc,'-disable-output'],f'{i}-verify')
        packed(out/f'{i}.ll.gz',invoke(out,['llvm-dis-18',bc,'-o','-'],f'{i}-ir'))
        invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',bc,'-o',w/f'{i}.o'],f'{i}-codegen')
        packed(out/f'{i}.o.gz',(w/f'{i}.o').read_bytes())
        invoke(out,['llvm-objdump-18','-dr',w/f'{i}.o'],f'{i}-disassembly')
        invoke(out,['llvm-readobj-18','--stack-sizes',w/f'{i}.o'],f'{i}-stack')
        invoke(out,['llvm-readelf-18','--symbols','--wide',w/f'{i}.o'],f'{i}-symbols')
    members=guest(out,w,ids=range(6))
    for n,b in members.items():packed(out/'loads'/(n+'.gz'),b)
    with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
    print('Six stock KVM load attempts complete; no entry executed',flush=True)
if __name__=='__main__':main()
