"""Reconstruct primary extracts from six original packed KVM exports."""
from pathlib import Path
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT)); from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'))
from archive_replay import expand_run,check_archive
sys.path.insert(0,str(ROOT/'tools/eval/whole_image')); from publication import submit


def main():
    state=json.loads((ROOT/'.build/wk-whole-kernel/accounting-python-current.json').read_text())
    assert state['rc']==0
    raw=Path(state['raw']); archives=sorted((raw/'main/kvm').glob('*-output.tar.gz'))+sorted((raw/'preflight/kvm').glob('*-output.tar.gz'))
    assert len(archives)==6
    normalized=[check_archive(p) for p in archives]
    with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('repository/runtime/__init__.py','')
        for name in ['runtime/measure/measurement.py','tools/eval/whole_image/publication.py',
                     'experiments/eval/accounting-python-agent-20261019/report.py']:
            z.write(ROOT/name,'repository/'+name)
    with tempfile.TemporaryDirectory(prefix='wk-python-packed-') as folder:
        temp=Path(folder); virtual=temp/'raw'
        for name in ['main','preflight']:expand_run(raw/name,virtual/name)
        with zipfile.ZipFile(raw/'readers.zip') as z:z.extractall(temp)
        report=temp/'repository/experiments/eval/accounting-python-agent-20261019/report.py'
        out=temp/'tables';out.mkdir()
        shutil.copyfile(HERE/'analysis.md',out/'analysis.md')
        shutil.copyfile(HERE/'setup-refusals.csv',out/'setup-refusals.csv')
        shutil.copyfile(HERE/'charged-preparation.csv',out/'charged-preparation.csv')
        code='import importlib.util,sys;from pathlib import Path;s=importlib.util.spec_from_file_location("study",sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.readback(Path(sys.argv[2]),Path(sys.argv[3]),publish=False)'
        p=subprocess.run([sys.executable,'-c',code,str(report),str(virtual),str(out)],capture_output=True)
        (raw/'packed-replay-output.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0))
        assert p.returncode==0,p.stderr.decode()
        checked=[]
        for path in sorted(out.rglob('*.csv')):
            name=str(path.relative_to(out))
            if name in {'setup-refusals.csv','charged-preparation.csv'}:continue  # Fixed setup inputs, not regenerated tables.
            assert path.read_bytes()==(HERE/name).read_bytes(),name
            checked.append(dict(table=name,bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),result='byte-identical from original packed guest outputs',
                new_compiler_calls=0,new_KVM_calls=0))
    table(HERE,'packed-replay',checked)
    table(HERE,'replay-summary',[dict(packed_KVM_outputs=6,failed_initial_KVM=1,
        tables=len(checked),normalized_member_readbacks=sum(r['actual_member_byte_readbacks'] for r in normalized),
        compiler_calls=0,KVM_calls=0,scope='six eligible guest exports; failed initial boot retained separately without application credit')])
    (raw/'packed-replay.json.gz').write_bytes(gzip.compress(json.dumps(dict(tables=checked,normalized=normalized)).encode(),mtime=0))
    with(HERE/'analysis.md').open('a')as f:f.write('\n[Packed replay](packed-replay.csv) reconstructs all '+str(len(checked))+' primary/control table parts byte-for-byte fromsix original packed eligible KVM outputs using the frozen reader. '+str(sum(r['actual_member_byte_readbacks']for r in normalized))+' normalized members also match their original archives. No compiler orKVM isrerun. The initial failed boot remains separate andhas0 application credit.\n')
    submit(ROOT,[HERE/'packed-replay.csv',HERE/'replay-summary.csv',HERE/'analysis.md',Path(__file__),HERE/'report.py'],
        note=f'WK interpreter study replays {len(checked)} table parts exactly fromsix original KVM exports;0compiler/KVM reruns. Initial failed boot retained separately;retirement waits for exact data push.')
    print(json.dumps(dict(tables=len(checked),packed_outputs=6)),flush=True)


if __name__=='__main__': main()
