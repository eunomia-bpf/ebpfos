#!/usr/bin/env python3
"""Build original upstream read_zero versions as trusted native exports."""
import argparse,gzip,json,os,subprocess,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
COMMIT='ab04de8ec235ab03573e7ef33b21c357ba248b5f'
def packed(p,x):p.write_bytes(gzip.compress(json.dumps(x).encode()))
def function(source):
 a=source.index('static ssize_t read_zero(');b=source.index('\n}',a)+2;return source[a:b]+'\n'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=8);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);fd=os.open(r/'build.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd);start=time.monotonic_ns();rc=1
 def run(label,args):
  args=list(map(str,args));packed(r/(label+'-command.json.gz'),dict(argv=args))
  with gzip.open(r/(label+'.log.gz'),'wb')as f:
   q=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   for block in iter(lambda:q.stdout.read(65536),b''):f.write(block)
   code=q.wait()
  packed(r/(label+'-exit.json.gz'),dict(returncode=code));print(label,code,flush=True)
  if code:raise subprocess.CalledProcessError(code,args)
 try:
  w.mkdir(parents=True,exist_ok=True);source=w/'source';source.mkdir();image=w/'image';image.mkdir();pin=subprocess.check_output(['git','-C',ROOT/'kernel','rev-parse','HEAD']).decode().strip()
  with subprocess.Popen(['git','-C',ROOT/'kernel','archive',pin],stdout=subprocess.PIPE)as archive:
   q=subprocess.run(['tar','-xf','-','-C',source],stdin=archive.stdout);archive.stdout.close();code=archive.wait();assert not code and not q.returncode
  data=urllib.request.urlopen('https://api.github.com/repos/gregkh/linux/commits/'+COMMIT,timeout=30).read();(r/'upstream-commit.json.gz').write_bytes(gzip.compress(data));metadata=json.loads(data);parent=metadata['parents'][0]['sha']
  bodies={}
  for label,revision in [('before',parent),('fixed',COMMIT)]:
   url='https://raw.githubusercontent.com/gregkh/linux/'+revision+'/drivers/char/mem.c';body=urllib.request.urlopen(url,timeout=30).read();(r/(label+'-upstream-mem.c.gz')).write_bytes(gzip.compress(body));bodies[label]=function(body.decode())
  current=function((source/'drivers/char/mem.c').read_text());assert current==bodies['fixed'],'current function diverges from upstream fixed body; stop rather than silently rebase'
  for label,body in bodies.items():
   root='wk_'+label+'_read_zero';definition=body.replace('static ssize_t read_zero(', 'ssize_t '+root+'(',1)
   unit='#include <linux/fs.h>\n#include <linux/sched/signal.h>\n#include <linux/uaccess.h>\n#include <linux/module.h>\nssize_t '+root+'(struct file *, char __user *, size_t, loff_t *);\n'+definition+'EXPORT_SYMBOL_GPL('+root+');\n'
   (source/'drivers/char'/('wk_zero_'+label+'.c')).write_text(unit);(r/(label+'-source.c.gz')).write_bytes(gzip.compress(body.encode()));(r/(label+'-unit.c.gz')).write_bytes(gzip.compress(unit.encode()))
  with(source/'drivers/char/Makefile').open('a')as f:f.write('\nobj-y += wk_zero_before.o wk_zero_fixed.o\n')
  config=Path('/workspaces/canonical/20261006-2d3e88d9f/kernel.config').read_bytes();(image/'.config').write_bytes(config);(r/'before.config.gz').write_bytes(gzip.compress(config))
  run('config',[source/'scripts/config','--file',image/'.config','--enable','MODULES','--enable','MODULE_UNLOAD','--enable','LIVEPATCH','--disable','UNWINDER_GUESS','--enable','UNWINDER_ORC'])
  packed(r/'protocol.json.gz',dict(kernel_commit=pin,upstream_commit=COMMIT,upstream_parent=parent,stable_tree='gregkh/linux linux-6.1.y history; upstream fix, not a claimed separate backport',function='read_zero',fixed_body_identical_to_current=True,trust='image-resident native C; not verified BPF',canonical_IR_BTF_image_copies=0))
  make=['make','-C',source,'O='+str(image),'LLVM=-18','LLVM_IAS=1'];run('olddefconfig',make+['olddefconfig']);(r/'after.config.gz').write_bytes(gzip.compress((image/'.config').read_bytes()));run('image-build',make+['-j'+str(a.jobs),'bzImage','modules']);rc=0
 finally:
  packed(r/'build-exit.json.gz',dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start));(r/'build.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 return rc
if __name__=='__main__':raise SystemExit(main())
