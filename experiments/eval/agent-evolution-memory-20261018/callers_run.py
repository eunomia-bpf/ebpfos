"""Exercise composed real callers through the shared named session transport."""
from pathlib import Path
import gzip
import json
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent

def main():
    state=json.loads((ROOT/'.build/wk-whole-kernel/memory-callers-current.json').read_text())
    work=Path(state['build']);raw=Path(state['raw']);out=HERE/'callers'
    parent=raw.parent
    with zipfile.ZipFile(parent/'consumed-inputs.zip') as archive:
        for name in ['crypto-client','libsodium.so.23','libc.so.6','ld-linux-x86-64.so.2']:
            (work/name).write_bytes(archive.read('build/'+name));(work/name).chmod(0o755)
    names=['can_vma_merge_left','can_vma_merge_right']
    for variant in ['original','policy64']:
        rows=json.loads((work/variant/'prepared/functions.json').read_text())
        assert len(rows)==2 and all(r['status']=='emitted' for r in rows)
        (work/(variant+'.json')).write_text(json.dumps(rows))
    (work/'sample.json').write_text(json.dumps([dict(function=n,slot=i,result_bits=0,scalar_differential=False)for i,n in enumerate(names)]))
    commands=[dict(op='status')]
    for i,variant in enumerate(['native','original','native','policy64','native']):
        if variant=='native':commands.append(dict(op='unlink',functions=names))
        else:commands.append(dict(op='link',functions=names,catalog=str(work/(variant+'.json'))))
        commands.append(dict(op='exec',argv=['/ld-linux-x86-64.so.2','--library-path','/','/crypto-client',f'/output/crypto-{i}','unlocked'],stdout=f'/output/workload-{i}.txt'))
    commands.append(dict(op='status'))
    (work/'commands.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in commands))
    files={name:str(work/name)for name in ['crypto-client','libsodium.so.23','libc.so.6','ld-linux-x86-64.so.2','observer.o']}
    files.update({'function-link':str(work/'runtime/controller'),'manager.o':str(work/'runtime/function_entries.bpf.o'),'sample.json':str(work/'sample.json')})
    plan=dict(image='/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage',files=files,
              controller='function-link',manager='manager.o',
              sessions=[dict(scope='global',catalog=str(work/'original.json'),commands=str(work/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],
              native='/ld-linux-x86-64.so.2 --library-path / /crypto-client /output/native-crypto unlocked > /output/native.txt',
              compare=[dict(native='native.txt',compiled=f'workload-{i}.txt')for i in range(5)],memory_mib=2048,timeout_seconds=600)
    (out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    (raw/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode(),mtime=0))
    argv=[sys.executable,str(ROOT/'tools/rt.py'),'run','--plan',str(out/'plan.json'),'--work',str(work/'pair'),'--out',str(raw/'pair')]
    p=subprocess.run(argv,cwd=ROOT,capture_output=True)
    (raw/'run.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
    print(json.dumps(dict(rc=p.returncode,raw=str(raw))),flush=True)
    if p.returncode:print((p.stdout+p.stderr).decode(errors='replace')[-3000:]);raise SystemExit(p.returncode)

if __name__=='__main__':main()
