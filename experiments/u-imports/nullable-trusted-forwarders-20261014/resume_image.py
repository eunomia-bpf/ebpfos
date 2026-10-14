# Resume only the Linux link/compression after the retained LTO link.
from pathlib import Path
import gzip,json,subprocess,os,shlex,struct,re,textwrap
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';output=B/'image-fixed';raw=ROOT/'results/u-nullable-trusted-forwarders-20261014/image-fixed';base=Path('/var/tmp/sc-native-inline-cr4-20261012/image');source=ROOT/'kernel';resolver=output/'native-resolver';pahole=output/'configured-pahole.py';wrapper=output/'configured-cc.py'
pahole.write_text(pahole.read_text().replace('/usr/bin/pahole',str(ROOT/'.build/p-native-objects-20261013/pahole/build/pahole')))
commands=json.load(gzip.open(raw/'native-link-commands.json.gz','rt'))
def run(label,command,env=None,data=None):
 command=list(map(str,command));p=subprocess.run(command,cwd=output,env=env,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1800)
 with gzip.open(raw/(label+'.resume.log.gz'),'wb') as f:f.write(p.stdout+p.stderr)
 commands.append(dict(label=label,command=command,cwd=str(output),rc=p.returncode))
 with gzip.open(raw/'native-link-commands.json.gz','wt') as f:json.dump(commands,f,indent=2)
 print(label,p.returncode,flush=True);p.check_returncode();return p.stdout
def saved(path):return shlex.split((base/path).read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'))
def dependencies(command):return ['-I'+str(base/x[2:]) if x.startswith('-I') and not Path(x[2:]).is_absolute() else x for x in command if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,'))]
script=(B/'relink.py').read_text();tail=script[script.index('    environment = '):script.index('\n\nif __name__')];exec(compile(textwrap.dedent(tail),str(B/'relink.py'),'exec'))
