"""Retire the completed accounting exploration after exact pushed data readback."""
from pathlib import Path
import gzip,json,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from retire_eval_raw import pushed_extracts,helpers
from publication import locked,submit_locked


def main():
    parent=ROOT/'.build/wk-whole-kernel/group-search-agent-current.json'
    child=ROOT/'.build/wk-whole-kernel/accounting-gnu-id-current.json'
    state=json.loads(parent.read_text());cli=json.loads(child.read_text())
    assert state['rc']==cli['rc']==0 and state['phase'].startswith('complete:')and cli['phase'].startswith('complete:')
    assert len(table_rows(HERE/'id-transfer','readback-replay'))==1
    if state.get('raw_retired'):return
    while True:
        try:checked=pushed_extracts(ROOT,HERE);break
        except AssertionError:pass
        print('Accounting exploration waits for exact pushed analyses/key CSVs',flush=True);time.sleep(30)
    records=[]
    for key in ['build','raw']:
        record=helpers.remove(Path(state[key]),'finished accounting exploration;exact recursive analysis/key CSV push checked;no active readers')
        assert record;records.append(record)
    receipt=ROOT/'.build/wk-whole-kernel'/('retired-'+Path(state['raw']).name+'.json.gz')
    receipt.write_bytes(gzip.compress(json.dumps(dict(records=records,pushed=sorted(checked))).encode(),mtime=0))
    table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(pushed_analyses_and_CSV_parts=len(checked),new_KVM_calls=0,new_compiler_calls=0,canonical_assets_removed=0,raw_replay_now_available=0)])
    total=sum(r['allocated_regular_file_path_bytes']for r in records)
    with locked(ROOT)as phase:
        analysis=HERE/'analysis.md';analysis.write_text(analysis.read_text()+f'\nAfter exact origin/main readback ofall {len(checked)} recursive analyses/key CSV parts, [retirement](retirement.csv) removes the finished accounting build/raw ({total} allocated regular-file path bytes,not net reclamation). The earlier reader replay remains a historical result;new raw replay isunavailable. [Push readback](retirement-readback.csv). Canonical assets,the two full corpora andthe active P9 census stay in place.\n')
        sub=HERE/'id-transfer/analysis.md';sub.write_text(sub.read_text()+'\nThe parent [retirement](../retirement.csv) later removes this finished nested build/raw after exact recursive source-data push;the committed outputs,decisions andprior reader-replay checks remain. No fresh raw replay isnow available.\n')
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text();text=text.replace('latest two full corpora and two owned builds <3 GB each.','latest two full corpora and one active census build <3 GB.')
        marker=' Finished accounting exploration'
        if marker not in text:text=text.rstrip()+f'\n\nFinished accounting exploration [build/raw retired](../eval/group-search-agent-20261019/retirement.csv):{total} allocated path bytes after pushed recursive extracts;not net reclamation.\n'
        status.write_text(text)
        submit_locked(ROOT,phase,[analysis,sub,HERE/'retirement.csv',HERE/'retirement-readback.csv',status,Path(__file__)],
            note=f'WK removed pushed finished groups_search/GNUid accounting build/raw:{total} allocated regular-file path bytes after {len(checked)} exact recursive analysis/CSV readbacks;0active readers,canonical/twofullcorpora/solecensus untouched.')
    state.update(raw_retired=True,phase='pushed;finished accounting build/raw retired;receipt queued');parent.write_text(json.dumps(state))
    cli.update(raw_retired=True,phase='pushed;finished nested accounting build/raw retired;receipt queued');child.write_text(json.dumps(cli))
    print(json.dumps(records),flush=True)


if __name__=='__main__':main()
