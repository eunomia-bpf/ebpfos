#!/usr/bin/env python3
"""Build trusted native TTY source versions and the existing global binder."""
import argparse,gzip,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=8);p.add_argument('--resume-from',type=Path,help='resume the owned source/build using the original raw build protocol');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);fd=os.open(r/'build.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd);start=time.monotonic_ns();rc=1
 def run(label,args):
  args=list(map(str,args));packed(r/(label+'-command.json.gz'),dict(argv=args))
  with gzip.open(r/(label+'.log.gz'),'wb')as log:
   q=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   for block in iter(lambda:q.stdout.read(65536),b''):log.write(block)
   status=q.wait()
  packed(r/(label+'-exit.json.gz'),dict(returncode=status));print(label,status,flush=True)
  if status:raise subprocess.CalledProcessError(status,args)
 try:
  w.mkdir(parents=True,exist_ok=True);source=w/'source';source.mkdir(exist_ok=bool(a.resume_from));image=w/'image';image.mkdir(exist_ok=bool(a.resume_from))
  if a.resume_from:
   pin=json.loads(gzip.decompress((a.resume_from/'protocol.json.gz').read_bytes()))['kernel_commit']
   packed(r/'source-extract.json.gz',dict(reused_owned_source=str(source),original_raw=str(a.resume_from)))
  else:
   pin=subprocess.check_output(['git','-C',ROOT/'kernel','rev-parse','HEAD']).decode().strip()
   with subprocess.Popen(['git','-C',ROOT/'kernel','archive',pin],stdout=subprocess.PIPE)as archive:
    q=subprocess.run(['tar','-xf','-','-C',source],stdin=archive.stdout,capture_output=True);archive.stdout.close();ar=archive.wait();packed(r/'source-extract.json.gz',dict(archive_rc=ar,tar_rc=q.returncode));assert not ar and not q.returncode
  # Existing native publication support is being developed concurrently. Keep
  # the exact four source inputs used here; do not edit or commit that lane.
  overlay=['arch/x86/include/asm/text-patching.h','arch/x86/kernel/alternative.c','kernel/ebpfos/function_entries.c','kernel/ebpfos/function_entry_slots.h']
  for name in overlay:
   data=((source if a.resume_from else ROOT/'kernel')/name).read_bytes();(source/name).write_bytes(data);(r/('support-'+name.replace('/','__')+'.gz')).write_bytes(gzip.compress(data))
  assert b'bpf_ebpfos_function_entries_open_native'in(source/'kernel/ebpfos/function_entries.c').read_bytes()
  fixed=(source/'drivers/tty/tty_baudrate.c').read_bytes();clear=b'\ttermios->c_cflag &= ~(CBAUD << IBSHIFT);\n';assert fixed.count(clear)==1
  for label,body in [('before',fixed.replace(clear,b'',1)),('fixed',fixed)]:
   name='wk_'+label+'_tty_termios_encode_baud_rate'
   prefix=''.join('#define '+n+' wk_'+label+'_'+n+'\n'for n in ['tty_termios_baud_rate','tty_termios_input_baud_rate','tty_termios_encode_baud_rate','tty_encode_baud_rate'])
   # Export metadata keeps the original C function/BTF prototype alive. The
   # ordinary compiler builds each complete upstream translation unit.
   data=prefix.encode()+body.replace(b'void tty_termios_encode_baud_rate(',b'__attribute__((__noinline__)) void tty_termios_encode_baud_rate(',1)
   (source/'drivers/tty'/('wk_tty_'+label+'.c')).write_bytes(data);(r/(label+'-source.c.gz')).write_bytes(gzip.compress(body));(r/(label+'-unit.c.gz')).write_bytes(gzip.compress(data))
  makefile=source/'drivers/tty/Makefile'
  if 'obj-y += wk_tty_before.o wk_tty_fixed.o'not in makefile.read_text():
   with makefile.open('a')as f:f.write('\nobj-y += wk_tty_before.o wk_tty_fixed.o\n')
  config=(image/'.config'if a.resume_from else Path('/var/tmp/wk-livepatch-tty-20261024-01/image/.config')).read_bytes();(image/'.config').write_bytes(config);(r/'before.config.gz').write_bytes(gzip.compress(config))
  packed(r/'protocol.json.gz',dict(kernel_commit=pin,scope='global native source-version trial and matched-image livepatch; not per-process',trust='image-resident native C; no BPF body admission required',stable='49c90d012ab47625e0b41a1d8d49b3ce1ca8a5a7',upstream='fada18c48d774b9e837928ecdce6a5d5fdd11ee7',historical_replay=True,canonical_IR_BTF_image_copies=0,jobs=a.jobs,entry='existing global TTY ftrace entry; native versions added as named exports'))
  make=['make','-C',source,'O='+str(image),'LLVM=-18','LLVM_IAS=1'];run('olddefconfig',make+['olddefconfig']);(r/'after.config.gz').write_bytes(gzip.compress((image/'.config').read_bytes()));run('image-build',make+['-j'+str(a.jobs),'bzImage','modules']);rc=0
 finally:
  packed(r/'build-exit.json.gz',dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start));(r/'build.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 return rc
if __name__=='__main__':raise SystemExit(main())
