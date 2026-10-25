"""Retire pushed duplicate exports and replay timing tables from packed KVM output."""
from pathlib import Path
import gzip, importlib.util, json, subprocess, sys, tempfile, zipfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'experiments/eval/named-file-costs'))
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from retire import pushed, remove
from runtime.measure.measurement import table
from publication import locked, submit_locked


def main():
    checked=pushed(HERE)
    state=json.loads((ROOT/'.build/wk-whole-kernel/task-select-timing-current.json').read_text())
    raw=Path(state['raw'])
    helper=ROOT/'experiments/eval/agent-evolution-memory-20261018/archive_replay.py'
    spec=importlib.util.spec_from_file_location('packed_exports',helper)
    exports=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exports)
    archives=sorted((raw/'primary/kvm').glob('*-output.tar.gz'))
    assert len(archives)==4
    for archive in archives:
        directory=archive.with_name(archive.name.removesuffix('-output.tar.gz'))
        if directory.exists():
            exports.check_archive(archive)
    with tempfile.TemporaryDirectory(prefix='wk-task-timing-replay-',dir=ROOT/'.build/wk-whole-kernel') as temporary:
        temp=Path(temporary)
        with zipfile.ZipFile(raw/'readers.zip') as archive:
            archive.extractall(temp/'reader')
        reader=temp/'reader/experiments/eval/task-file-success-costs/report.py'
        def replay(label):
            view=exports.expand_run(raw/'primary',temp/label)
            result=temp/(label+'-tables')
            command=subprocess.run([sys.executable,str(reader),str(view),str(result)],
                                   cwd=temp/'reader',capture_output=True)
            assert command.returncode==0,command.stderr.decode()
            checks=[]
            for p in sorted(result.glob('*.csv')):
                assert p.read_bytes()==(HERE/p.name).read_bytes(),p.name
                checks.append(dict(table=p.name,bytes=p.stat().st_size,byte_identical=True,
                                   original_normalized_reads=0,compiler_calls=0,KVM_calls=0))
            return checks
        replay('before-removal')
        records=[]
        for archive in archives:
            directory=archive.with_name(archive.name.removesuffix('-output.tar.gz'))
            record=remove(directory,'pushed duplicate normalized KVM exports; original packed outputs retained')
            if record:
                records.append(record)
        checks=replay('after-removal')
    table(HERE,'normalized-retirement',records)
    table(HERE,'normalized-retirement-readback',checks)
    removed=sum(r['allocated_regular_file_path_bytes'] for r in records)
    (raw/'normalized-retirement.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(records=records,pushed_analysis_and_CSVs=checked,replayed_tables=len(checks),
             actual_output_archives=4,compiler_calls=0,KVM_calls=0)).encode(),mtime=0))
    analysis=HERE/'analysis.md'
    analysis.write_text(analysis.read_text()+'\nAfter exact pushed analysis/CSV and archive-byte readback, '
        '[duplicate-export retirement](normalized-retirement.csv) removes '+str(removed)+
        ' allocated regular-file path bytes from four normalized KVM output directories. '
        'All four original packed outputs, serial logs and consumed inputs remain compressed. '
        '[Post-removal readback](normalized-retirement-readback.csv) reproduces '+str(len(checks))+
        ' primary tables without compiler/KVM calls.\n')
    with locked(ROOT) as phase:
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md'
        status.write_text(status.read_text().replace('Two active full corpora/latest scoped inputs retained;',
            'Older cost duplicate exports retired '+str(removed)+' allocated path bytes;'+
            str(len(checks))+' tables replayed. Two full corpora/latest scoped inputs retained;'))
        paths=[analysis,HERE/'normalized-retirement.csv',HERE/'normalized-retirement-readback.csv',Path(__file__),status]
        submit_locked(ROOT,phase,[str(p.relative_to(ROOT)) for p in paths],
            note='Retired older pushed WK task timing duplicate exports: '+str(removed)+
                 ' allocated path bytes; four original packed KVM outputs retained; '+str(len(checks))+
                 ' tables replayed after removal, zero compiler/KVM.')
    print(json.dumps(dict(removed_path_bytes=removed,tables_replayed=len(checks))),flush=True)


if __name__=='__main__':
    main()
