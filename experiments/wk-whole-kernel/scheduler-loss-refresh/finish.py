"""Retire this completed diagnostic after exact pushed analysis/key-data readback."""
from pathlib import Path
import csv,gzip,json,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from publication import published,locked,submit_locked,digest
from retire_eval_raw import pushed_extracts,helpers
def table(name,rows):
    with(HERE/(name+'.csv')).open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
def main():
    path=ROOT/'.build/wk-whole-kernel/scheduler-loss-refresh-current.json'
    state=json.loads(path.read_text());assert state['rc']==0
    if state.get('raw_retired'):print('already retired',flush=True);return
    sources=[HERE/'run.py',HERE/'report.py',HERE/'finish.py',
             HERE.parent/'publication.py',HERE.parent/'test_publication.py',
             ROOT/'experiments/wk-busybox-open/scoped.py',ROOT/'experiments/wk-busybox-open/test_module_scope.py']
    while True:
        try:
            checked=pushed_extracts(ROOT,HERE)
            if published(ROOT,{str(p.relative_to(ROOT)):digest(p.read_bytes())for p in sources}):break
        except AssertionError:pass
        print('Waiting for the existing publication interval; finished raw/build remain intact',flush=True)
        time.sleep(30)
    records=state.get('retirement_records',[])
    for target in [Path(state['build']),Path(state['raw'])]:
        if any(r['path']==str(target.relative_to(ROOT))for r in records):continue
        record=helpers.remove(target,'finished four-name diagnostic;source,analysis andall key CSVs exactly pushed')
        assert record;records.append(record)
        state['retirement_records']=records;path.write_text(json.dumps(state))
    receipt=ROOT/'.build/wk-whole-kernel'/('retired-'+Path(state['raw']).name+'.json.gz')
    receipt.write_bytes(gzip.compress(json.dumps(dict(records=records,pushed_analysis_and_CSVs=sorted(checked))).encode(),mtime=0))
    table('retirement',records)
    table('retirement-readback',[dict(pushed_analysis_and_CSVs=len(checked),source_files_exactly_pushed=len(sources),
        new_compiler_calls=0,new_KVM_calls=0,raw_replay_now_available=0,canonical_assets_removed=0)])
    with locked(ROOT)as phase:
        analysis=HERE/'analysis.md'
        analysis.write_text(analysis.read_text()+'\nAfter exact origin/main readback of all '+str(len(checked))+' analyses/key CSVs and7source files, [retirement](retirement.csv) removes the completed build andraw corpus,including the old canonical-frame duplicate. [Readback](retirement-readback.csv). Canonical IR/BTF/images andthe two full corpora remain;raw replay isnow unavailable. The small removal receipt is '+str(receipt.relative_to(ROOT))+'. These are allocated regular-file path bytes,not net filesystem reclamation. No compiler/KVM rerun ornew link iscredited.\n')
        copies=HERE/'canonical-input-copies.csv'
        with copies.open()as stream:reader=csv.DictReader(stream);fields=reader.fieldnames;rows=list(reader)
        for row in rows:row['state']='retired after exact pushed source/analysis/key-data readback;canonical source untouched'
        with copies.open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md'
        status.write_text(status.read_text().replace('two active owned builds each<3GB','one active census build<3GB'))
        submit_locked(ROOT,phase,[analysis,copies,HERE/'retirement.csv',HERE/'retirement-readback.csv',status],
            note='WK removed finished pushed four-name diagnostic raw/build:'+str(sum(r['allocated_regular_file_path_bytes']for r in records))+' allocated regular-file path bytes after exact recursive source/data push;old canonical-frame duplicate removed,canonical source untouched. Two full corpora andactive census retained.')
    state.update(raw_retired=True,phase='source/results pushed;raw/build retired;retirement receipt queued')
    path.write_text(json.dumps(state));print(records,flush=True)
if __name__=='__main__':main()
