"""Retire this finished scoped build/raw only after its exact evidence push."""
from pathlib import Path
import gzip
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT)); from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from retire_eval_raw import pushed_extracts,helpers
from publication import locked,submit_locked


def main():
    state_path=ROOT/'.build/wk-whole-kernel/accounting-python-current.json'
    state=json.loads(state_path.read_text()); assert state['rc']==0
    if state.get('raw_retired'):return
    assert len(table_rows(HERE,'packed-replay'))>0
    while True:
        try:
            checked=pushed_extracts(ROOT,HERE)
            break
        except AssertionError:pass
        print('Finished study waits for exact pushed analysis/CSV/source',flush=True)
        time.sleep(30)
    state=json.loads(state_path.read_text())
    records=[state['build_retirement']] if state.get('build_retirement') else []
    for name in ['build','raw']:
        if any(r['path']==str(Path(state[name]).relative_to(ROOT)) for r in records):continue
        record=helpers.remove(Path(state[name]),'finished scoped interpreter study; exact analysis/key CSV/source pushed; no active readers')
        assert record; records.append(record)
    receipt=ROOT/'.build/wk-whole-kernel'/('retired-'+Path(state['raw']).name+'.json.gz')
    receipt.write_bytes(gzip.compress(json.dumps(dict(records=records,pushed=sorted(checked))).encode(),mtime=0))
    table(HERE,'retirement',records)
    table(HERE,'retirement-readback',[dict(pushed_analyses_and_CSVs=len(checked),
        compiler_calls=0,KVM_calls=0,raw_replay_now_available=0,canonical_assets_removed=0)])
    with locked(ROOT)as phase:
        analysis=HERE/'analysis.md'
        analysis.write_text(analysis.read_text()+'\nAfter exact origin/main readback ofall '+str(len(checked))+' recursive analyses/key CSVs, [retirement](retirement.csv) removes the completed build/raw. The earlier packed replay remains a historical result;raw replay isnow unavailable. Canonical IR/BTF/images,two retained full corpora andthe active census remain. Allocated regular-file path bytes are not net filesystem reclamation. [Readback](retirement-readback.csv).\n')
        submit_locked(ROOT,phase,[analysis,HERE/'retirement.csv',HERE/'retirement-readback.csv',Path(__file__)],
            note='WK removed pushed finished interpreter build/raw:'+str(sum(r['allocated_regular_file_path_bytes'] for r in records))+' allocated file-path bytes after exact recursive source/data push;one active census build remains,canonical/twofullcorpora untouched.')
    state.update(raw_retired=True,phase='source/results pushed;finished scoped build/raw retired;receipt queued')
    state_path.write_text(json.dumps(state)); print(json.dumps(records),flush=True)


if __name__=='__main__':main()
