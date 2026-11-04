#!/usr/bin/env python3
"""Two real CAS-to-OR shapes, stock loads and separate native/JIT controls."""
import argparse,base64,csv,gzip,io,json,os,shlex,shutil,subprocess,tarfile,time
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from kvm_guest import GuestProcess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,b):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))

def invoke(out,args,name):
    args=list(map(str,args));p=subprocess.run(args,capture_output=True)
    packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
    return p.stdout

def guest(out,w,ids=(0,1,2,3,4,5),execute=None,objects=None,label="",image=None):
    prefix=label if label.endswith('-') else label+"-" if label else ""
    objects=objects or w
    fs=w/(label+'guest/fs');fs.mkdir(parents=True)
    for name in ['bin','dev','proc','objects','output']:(fs/name).mkdir()
    for src,dst in [(Path('/bin/busybox'),fs/'bin/busybox'),(execute or w/'loader',fs/'loader')]:
        shutil.copyfile(src,dst);dst.chmod(0o755)
    if execute:shutil.copyfile(w/'executor',fs/'executor');(fs/'executor').chmod(0o755)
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
    packed(out/(prefix+'cpio.log.gz'),cpio.stderr);packed(fs.parent/'initramfs.gz',cpio.stdout)
    args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','4096','-kernel',str(image or CANONICAL/'image.bzImage'),'-initrd',str(fs.parent/'initramfs.gz'),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
    packed(out/(prefix+'qemu-command.json.gz'),json.dumps(args).encode())
    serial=fs.parent/'serial.log'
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
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--execution-image',type=Path,default=ROOT/'.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage')
    args=parser.parse_args()
    out=args.out.resolve();out.mkdir();w=out/'work';w.mkdir()
    for n in ['run.py','collapse.cpp','wrapper.cpp','load.cpp','execute.cpp','btf.cpp']:packed(out/(n+'.gz'),(HERE/n).read_bytes())
    inputs=[('irq_work_claim','11e9ce15d4f2882ab755745d9bcf1947ad1d9997cc4e06b15ee5b141edb73d6d'),
            ('ring_buffer_record_off','3980707285aed6508491503a0f2bfdaeefee50b3f5576f5e1f220cefc6f7dbc4')]
    import zipfile
    records=[]
    for name,key in inputs:
        recordpath=ROOT/'results/wk-cache/records'/key[:2]/(key+'.zip')
        with zipfile.ZipFile(recordpath) as archive:record=json.loads(archive.read('record.json'))
        h=record['outputs']['unit'];blob=ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz')
        unit=gzip.decompress(blob.read_bytes());(w/(name+'-unit.bc')).write_bytes(unit)
        packed(out/(name+'-unit.bc.gz'),unit)
        records.append(dict(function=name,record_path=str(recordpath),unit_path=str(blob),**record))
    packed(out/'input-records.json.gz',json.dumps(records).encode())
    with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as stream:
        rows=[]
        for line in stream:
            row=json.loads(line)
            if row['function'] in [name for name,key in inputs]:rows.append(row)
    packed(out/'wk-rows.json.gz',json.dumps(rows).encode())
    saved=ROOT/'results/proto-bitmap-word-loop-20261011/driver.gz'
    driver=w/'driver';driver.write_bytes(gzip.decompress(saved.read_bytes()));driver.chmod(0o755)
    packed(out/'driver.gz',driver.read_bytes())
    invoke(out,['clang++-18','--version'],'compiler')
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
    for tool in ['collapse','wrapper']:
        invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE/(tool+'.cpp'),'-o',w/tool],tool+'-build')
    common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
    libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
    invoke(out,[*common,HERE/'load.cpp',*libs,'-o',w/'loader'],'loader-build')
    invoke(out,[*common,HERE/'btf.cpp',*libs,'-o',w/'btf'],'btf-build')
    native=[]
    variants=[]
    for group,(name,key) in enumerate(inputs):
        unit=w/(name+'-unit.bc');base=w/(name+'-driver.bc')
        invoke(out,[driver,'--input',unit,'--entry',name,'--btf',CANONICAL/'vmlinux.btf','--out',base],name+'-driver')
        invoke(out,[w/'wrapper',unit,name,'native',w/(name+'-native.bc')],name+'-native-wrapper')
        invoke(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/(name+'-native.bc'),'-o',w/(name+'-native.o')],name+'-native-codegen')
        packed(out/(name+'-native.o.gz'),(w/(name+'-native.o')).read_bytes());native.append(w/(name+'-native.o'))
        invoke(out,['objdump','-dr',w/(name+'-native.o')],name+'-native-disassembly')
        for shape in ['original','collapse']:
            changed=w/(name+'-'+shape+'.bc')
            invoke(out,[w/'collapse',base,name,shape,changed],name+'-'+shape+'-change')
            for linkage in ['global','static']:
                i=len(variants);bc=w/f'{i}.bc'
                invoke(out,[w/'wrapper',changed,name,linkage,bc],str(i)+'-linkage')
                packed(out/f'{i}.bc.gz',bc.read_bytes())
                packed(out/f'{i}.ll.gz',invoke(out,['llvm-dis-18',bc,'-o','-'],str(i)+'-ir'))
                invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',bc,'-o',w/f'{i}.o'],str(i)+'-codegen')
                packed(out/f'{i}.o.gz',(w/f'{i}.o').read_bytes())
                invoke(out,['llvm-objdump-18','-dr',w/f'{i}.o'],str(i)+'-disassembly')
                invoke(out,['llvm-readobj-18','--stack-sizes',w/f'{i}.o'],str(i)+'-stack')
                packed(out/(str(i)+'-btf.csv.gz'),invoke(out,[w/'btf',w/f'{i}.o'],str(i)+'-btf'))
                variants.append(dict(object=i,function=name,shape=shape,linkage=linkage))
    packed(out/'variants.json.gz',json.dumps(variants).encode())
    invoke(out,[*common,HERE/'execute.cpp',*native,*libs,'-pthread','-o',w/'executor'],'executor-build')
    members=guest(out,w,ids=range(8),label='load-')
    for n,b in members.items():packed(out/'loads'/(n+'.gz'),b)
    # Only run accepted static collapsed objects; no source entry is run after rejection.
    selected=[3,7]
    for i in selected:
        assert json.loads(members[str(i)+'.json'])['rc']==0
    # Reuse transport with a fresh object wrapper script to provide names.
    script=w/'execute-dispatch';script.write_text('#!/bin/busybox sh\ncase "$1" in\n*/3.o) /executor "$1" irq_work_claim;;\n*/7.o) /executor "$1" ring_buffer_record_off;;\nesac\n');script.chmod(0o755)
    # Place the static executor alongside dispatch by enhancing the copied transport below.
    members=guest(out,w,ids=selected,execute=script,label='exec-',image=args.execution_image.resolve())
    for n,b in members.items():packed(out/'executions'/(n+'.gz'),b)
    with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
    for i in selected:assert members[str(i)+'.rc'].strip()==b'0', 'Execution helper failed for '+str(i)
    print('Eight stock loads and accepted native/JIT execution controls complete',flush=True)
if __name__=='__main__':main()
