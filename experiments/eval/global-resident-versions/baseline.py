"""Retain the old global service's actual candidate-only request behavior."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.link.pipeline import guest

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/global-resident-current.json').read_text());raw,work=Path(s['raw']),Path(s['build']);files={}
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:
  for name in z.namelist():
   if name.startswith('build/'):
    short=name.removeprefix('build/');p=work/short
    if p.exists():files[short]=p
 with zipfile.ZipFile(ROOT/'results/wk-entry-switch-kfunc-20261019T023516Z/consumed-inputs.zip')as z:
  old=work/'old-controller';old.write_bytes(z.read('build/function-link'));old.chmod(0o755)
 files['function-link']=old
 name='is_mergeable_anon_vma';commands=[dict(op='link',functions=[name],catalog='/catalog-v0.json'),dict(op='link',functions=[name],catalog='/catalog-v1.json'),dict(op='link',functions=[name],candidates={name:1}),dict(op='unlink',functions=[name])]
 p=work/'old-commands.jsonl';p.write_text(''.join(json.dumps(r)+'\n'for r in commands));files['commands.jsonl']=p
 (raw/'old-commands.jsonl.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));(raw/'baseline-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 with zipfile.ZipFile(raw/'baseline-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.write(old,'old-controller');z.write(p,'commands.jsonl')
 launch='/bin/busybox --install -s /bin\nmkdir -p /output/control\n/function-link /catalog-v0.json /manager.o commands /commands.jsonl /output/control > /output/replies.jsonl 2> /output/controller.log\necho $? > /output/controller.rc\n'
 guest(work/'old-control',raw/'kvm',Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage'),files,launch,'old-control',memory_mib=4096,timeout_seconds=600,retire_staging=True)
 print('old service behavior retained;not an expected-version selection pass',flush=True)

if __name__=='__main__':main()
