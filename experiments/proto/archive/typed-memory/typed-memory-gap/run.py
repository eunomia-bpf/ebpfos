#!/usr/bin/env python3
"""Replay U's existing typed-memory objects in one modified-kernel KVM guest."""
import argparse,base64,gzip,json,re,shutil,subprocess,sys,tarfile,time,io,hashlib
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file()) / "tools"))
from kvm_guest import GuestProcess
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
CASES=[('chain-trusted','device_is_bound'),('chain-untrusted','device_is_bound'),
       ('current-task','task_prio'),('global-trusted','task_prio'),
       ('global-untrusted','task_prio'),('list-write','__bpf_lru_node_move_to_free')]
def main():
 p=argparse.ArgumentParser();p.add_argument('--objects',type=Path,required=True)
 p.add_argument('--image',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 baseline={}
 with gzip.open(ROOT/'results/wk-20261009T212020Z/per-function.jsonl.gz','rt') as f:
  for l in f:
   row=json.loads(l)
   if row['function'] in {name for _,name in CASES}:baseline[row['function']]=row
 with gzip.open(a.out/'wk-baseline.json.gz','wt') as f:json.dump(baseline,f,indent=2)
 fs=a.out/'work/fs'
 for name in ['bin','dev','proc','sys','output']:(fs/name).mkdir(parents=True,exist_ok=True)
 shutil.copy2('/bin/busybox',fs/'bin/busybox');shutil.copy2(a.objects/'control',fs/'control')
 lines=['#!/bin/busybox sh','/bin/busybox mount -t devtmpfs devtmpfs /dev',
        '/bin/busybox mount -t proc proc /proc','/bin/busybox mount -t sysfs sysfs /sys','/bin/busybox uname -a','cd /']
 for label,name in CASES:
  for ext in ['.o','.fields']:shutil.copy2(a.objects/(label+ext),fs/(label+ext))
  lines += [f'/control {label}.o {label}.fields load > /output/{label}.stdout 2>&1',
            f'echo $? > /output/{label}.exit',f'/bin/busybox mv {label}.o.verifier /output/{label}.verifier']
 lines += ['/control list-write.o empty.fields load > /output/list-no-authority.stdout 2>&1',
           'echo $? > /output/list-no-authority.exit','/bin/busybox mv list-write.o.verifier /output/list-no-authority.verifier',
           '/control calibrate > /output/calibration.stdout 2>&1','/bin/busybox mv *.verifier /output/',
           'echo GAP_RESULTS_BEGIN','/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64',
           'echo GAP_RESULTS_END','echo GAP_COMPLETE','/bin/busybox sync', '/bin/busybox sleep 1', '/bin/busybox poweroff -f']
 (fs/'init').write_text('\n'.join(lines)+'\n');(fs/'init').chmod(0o755)
 listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
 cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,capture_output=True,check=True).stdout
 initrd=a.out/'work/initramfs.gz';initrd.write_bytes(gzip.compress(cpio,compresslevel=1))
 argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','1024','-kernel',a.image,'-initrd',initrd,'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']))
 image_hash=hashlib.sha256(a.image.read_bytes()).hexdigest()
 serial=a.out/'work/serial'
 with serial.open('wb') as f:
  proc=GuestProcess(argv,stdout=f,stderr=subprocess.STDOUT, timeout=120);deadline=time.monotonic()+120
  try:
   while proc.poll() is None and time.monotonic()<deadline:
    if b'GAP_COMPLETE' in serial.read_bytes():break
    time.sleep(.5)
  finally:
   proc.shutdown()
 raw=serial.read_bytes()
 with gzip.open(a.out/'serial.gz','wb') as f:f.write(raw)
 if b'GAP_COMPLETE' not in raw:raise RuntimeError('incomplete guest; serial retained')
 encoded=raw.split(b'GAP_RESULTS_BEGIN',1)[1].split(b'GAP_RESULTS_END',1)[0]
 data=base64.b64decode(b''.join(encoded.split()),validate=True)
 (a.out/'guest-output.tar.gz').write_bytes(data)
 rows=[]
 with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as f:
  for label,name in CASES+[('list-no-authority','__bpf_lru_node_move_to_free')]:
   stdout=f.extractfile('./'+label+'.stdout').read().decode(errors='replace')
   verifier=f.extractfile('./'+label+'.verifier').read().decode(errors='replace')
   rc=re.search(r'CASE .* rc=(-?\d+)',stdout)
   rows.append(dict(case=label,function=name,load_rc=int(rc[1]) if rc else None,
                    wk_own_body_verdict=baseline[name].get('own_body_verdict'),
                    wk_admitted=baseline[name]['admitted'],stdout=stdout,verifier_tail=verifier[-2000:]))
 with gzip.open(a.out/'rows.json.gz','wt') as f:json.dump(rows,f,indent=2)
 # Preserve the experimental hook source that supplied typed context; no image copy.
 for label,path in [('memory-control',ROOT/'kernel/kernel/ebpfos/memory_control.c'),
                    ('loader-source',ROOT/'tests/typed-kernel-memory/control.cpp'),
                    ('wrapper-source',ROOT/'tests/typed-kernel-memory/prepare.cpp')]:
  with gzip.open(a.out/(label+'.gz'),'wb') as f:f.write(path.read_bytes())
 with gzip.open(a.out/'command.json.gz','wt') as f:json.dump(dict(argv=argv,image_sha256=image_hash,scope='three source functions, load-only, experimental program-type hooks; no whole-image estimate'),f)
 shutil.rmtree(a.out/'work');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
