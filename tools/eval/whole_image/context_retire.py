"""Retire the scoped readmission build after its exact analysis and CSVs are pushed."""
from pathlib import Path
import gzip, json, os, stat, subprocess, sys, tempfile, time, zipfile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
from retire import pushed, remove
from runtime.measure.measurement import table
from publication import locked, submit_locked


from tools.eval.cli import command as evaluation_command

def main():
    state_path=ROOT/'.build/wk-whole-kernel/context-readmission-current.json'
    state=json.loads(state_path.read_text())
    out, raw, work=map(Path,[state['out'],state['raw'],state['build']])
    if not work.exists():
        print('Owned readmission build already retired')
        return
    while True:
        try:
            checked=pushed(out)
            break
        except RuntimeError:
            if '--watch' not in sys.argv:
                raise
            time.sleep(30)
    with zipfile.ZipFile(raw/'derived-inputs.zip') as archive:
        assert archive.testzip() is None
        for p in work.rglob('*'):
            mode=p.lstat().st_mode
            if stat.S_ISREG(mode):
                assert archive.read('build/'+str(p.relative_to(work)))==p.read_bytes()
            elif stat.S_ISLNK(mode):
                assert archive.read('symlinks/'+str(p.relative_to(work))).decode()==os.readlink(p)
        record=remove(work,'pushed readmission build; derived inputs and actual KVM outputs retained compressed')
        with tempfile.TemporaryDirectory(prefix='wk-context-retired-',dir=ROOT/'.build/wk-whole-kernel') as temporary:
            temp=Path(temporary)
            for name in archive.namelist():
                if name.startswith('repository/'):
                    p=temp/name
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(archive.read(name))
            result=temp/'tables'
            result.mkdir()
            (result/'preparation.csv').write_bytes((out/'preparation.csv').read_bytes())
            reader=temp/'repository/tools/eval/whole_image/context_report.py'
            command=subprocess.run([*evaluation_command(reader),str(raw),str(result)],capture_output=True)
            assert command.returncode==0,command.stderr.decode()
            replay=0
            for p in result.glob('*.csv'):
                if p.name=='preparation.csv':
                    continue  # This is the consumed host-preparation table.
                assert p.read_bytes()==(out/p.name).read_bytes(),p.name
                replay+=1
    table(out,'build-retirement',[record])
    table(out,'retirement-readback',[dict(pushed_analyses_and_tables=checked,
        primary_tables_replayed=replay,owned_build_absent=not work.exists(),compiler_calls=0,KVM_calls=0)])
    (raw/'build-retirement.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(record=record,checked=checked,replayed_tables=replay)).encode(),mtime=0))
    state['phase']='pushed; owned readmission build retired; compressed actual inputs and outputs retained'
    state_path.write_text(json.dumps(state))
    analysis=out/'analysis.md'
    analysis.write_text(analysis.read_text()+'\nAfter exact pushed analysis/CSV and archive readback, '
        '[build retirement](build-retirement.csv) removes '+str(record['allocated_regular_file_path_bytes'])+
        ' allocated regular-file path bytes. The archived reader reproduces '+str(replay)+
        ' primary tables after removal with zero compiler/KVM calls. Canonical image/BTF remain borrowed.\n')
    with locked(ROOT) as phase:
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md'
        status.write_text(status.read_text().replace(
            'Two owned builds:completed census<1GB+24MB readmission;',
            'One owned build:completed census<1GB;readmission retired '+
            str(record['allocated_regular_file_path_bytes'])+' allocated path bytes after push,'+
            str(replay)+' tables replayed;'))
        paths=[analysis,out/'build-retirement.csv',out/'retirement-readback.csv',status,Path(__file__)]
        submit_locked(ROOT,phase,[str(p.relative_to(ROOT)) for p in paths],
            note='WK retired pushed readmission build: '+str(record['allocated_regular_file_path_bytes'])+
                 ' allocated regular-file path bytes; '+str(checked)+' exact pushed analysis/CSV checks; '+
                 str(replay)+' post-removal table replays, no compiler/KVM. Actual inputs/outputs compressed.')
    print(json.dumps(dict(record=record,replayed_tables=replay)),flush=True)
