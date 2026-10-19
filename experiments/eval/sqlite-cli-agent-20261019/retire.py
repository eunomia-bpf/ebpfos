"""Retire the finished scoped raw/build only after exact pushed key data readback."""
from pathlib import Path
import gzip,importlib.util,json,stat,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measurement import table,table_rows
from replay import check
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'));from archive_replay import check_archive
spec=importlib.util.spec_from_file_location('cli_retirement_helpers',ROOT/'experiments/eval/named-file-costs/retire.py');helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked
from retire_eval_raw import pushed_extracts

def main():
 state_path=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json';state=json.loads(state_path.read_text())
 if state.get('raw_retired'):return
 assert state['phase']=='six primary KVM/packed replay andmain integration pushed;retirement pending'
 raw,work=Path(state['raw']),Path(state['build']);pushed=len(pushed_extracts(ROOT,HERE))
 result,replayed=check(raw,HERE/'measurement-readback');assert result['boots']==6 and len(replayed)==state['primary_tables']
 archives=sorted(raw.rglob('*-output.tar.gz'));assert len(archives)==9;normalized=[check_archive(p)for p in archives]
 def size(p):return sum(s.st_blocks*512 for q in p.rglob('*')if stat.S_ISREG((s:=q.lstat()).st_mode))
 records=[]
 for p in sorted([raw,work],key=size,reverse=True):
  record=helpers.remove(p,'finished scoped study;all recursive analysis/key CSV bytes pushed;all primary packed tables replayed beforedeletion')
  assert record,'active reader retains this path;no deletion credit';records.append(record)
 total=sum(r['allocated_regular_file_path_bytes']for r in records)
 table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(pushed_analysis_and_CSVs=pushed,primary_tables_replayed=len(replayed),packed_outputs_checked=len(archives),normalized_member_readbacks=sum(r['actual_member_byte_readbacks']for r in normalized),allocated_path_bytes_removed=total,raw_replay_now_available=0,new_compiler_calls=0,new_KVM_calls=0)])
 # This small cleanup diagnostic is not a new execution-results corpus.
 (ROOT/'.build/wk-whole-kernel/sqlite-cli-retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,normalized=normalized,pushed=pushed,new_compiler_calls=0,new_KVM_calls=0)).encode(),mtime=0))
 state.update(phase='pushed;finished CLI raw/build retired;key data andhistorical packed replay retained',raw_retired=True);state_path.write_text(json.dumps(state))
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+f'\nAfter exact origin/main readback of{pushed} recursive analyses/key CSVs,all{len(replayed)} primary tables replay byte-identically fromthe packed KVM exports. The finished owned raw/build then retire,largest first:{total} allocated regular-file path bytes. [Retirement](retirement.csv),[readback](retirement-readback.csv). Raw/replay/derived-object paths cited above are nowhistorical;the packed receipts andderived source archive aredeleted. Committed source,analyses andkey extracts remain;a fresh raw replay isno longer available.0 new KVM/compiler calls.\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';t=status.read_text();t=t.replace('Census plusactive CLI study builds each<3GB;two WK builds.',f'CLI raw/build retired {total} allocated path bytes after pushed data/replay;one active census build<3GB.');status.write_text(t)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'retirement-readback.csv',status]],note=f'WK removed finished pushed CLI scoped raw/build,largest first:{total} allocated regular-file path bytes after{pushed} exact recursive analysis/CSV readbacks and{len(replayed)} packed primary table replays.9 normalized exports checked;raw replay nowunavailable,historical replay/source/key data retained ascommitted. Two latest full censuses/cache/borrowed canonical assets untouched;one active owned census build remains.')
 print(json.dumps(dict(removed_allocated_path_bytes=total,packed_tables_replayed=len(replayed))),flush=True)

if __name__=='__main__':main()
