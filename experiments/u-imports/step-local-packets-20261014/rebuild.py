from pathlib import Path
import gzip,json,subprocess,tarfile,io,shutil,hashlib
root=Path('/workspaces/repository');b=root/'.build/u-step-packets-20261014';r=root/'results/u-step-packets-20261014';snapshot=b/'current-source';snapshot.mkdir(exist_ok=True)
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip();archive=subprocess.check_output(['git','archive',head,'tools/componentizer','tools/ownership'],cwd=root)
(r/'compiler-source-before.tar.gz').write_bytes(gzip.compress(archive))
with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(snapshot,filter='data')
(r/'source-head.gz').write_bytes(gzip.compress(head.encode()))
args=json.loads(gzip.open(r/'build.gz','rt').readline())['argv'];args=[str(snapshot/'tools/componentizer/idioms/constant_loop_counts.cpp') if x.endswith('/constant_loop_counts.cpp') else x for x in args]
for arm in ['before','after']:
 if arm=='after':
  for n in ['prefix_local_storage.h','returning_loop_steps.h','bounded_loop_callbacks.h']:(snapshot/'tools/componentizer/idioms'/n).write_bytes((root/'tools/componentizer/idioms'/n).read_bytes())
 command=args.copy();command[command.index('-o')+1]=str(b/(arm+'.so'));p=subprocess.run(command,capture_output=True,cwd=root);(r/('build-current-'+arm+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=p.returncode)).encode()+b'\n'+p.stderr));print(arm,p.returncode,p.stderr.decode()[-1200:],flush=True);p.check_returncode()
 print(arm,hashlib.sha256((b/(arm+'.so')).read_bytes()).hexdigest(),flush=True)
