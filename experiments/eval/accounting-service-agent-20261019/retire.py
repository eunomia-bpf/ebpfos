"""Retire only pushed, inactive service-study duplicates; replay packed receipts."""
from pathlib import Path
import gzip,importlib.util,json,stat,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location('retirement_helpers',ROOT/'experiments/eval/named-file-costs/retire.py');helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
sys.path.insert(0,str(ROOT/'experiments/eval/agent-evolution-memory-20261018'));from archive_replay import check_archive
from replay import check
from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';state=json.loads(state_path.read_text())
 if state['phase'].startswith('pushed;'):return
 assert state['phase'].startswith('six primary KVM/all checks/packed replay verified;'),state['phase']
 raw,work=Path(state['raw']),Path(state['build']);published=helpers.pushed(HERE)
 expected=len(table_rows(HERE,'packed-replay'));result,replayed=check(raw,HERE);assert result['boots']==6 and len(replayed)==expected
 archives=sorted(raw.rglob('*-output.tar.gz'));assert len(list((raw/'kvm').glob('*-output.tar.gz')))==6
 normalized=[check_archive(p)for p in archives]
 with zipfile.ZipFile(raw/'derived-build.zip')as z:
  assert z.testzip()is None
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:assert z.read(str(p.relative_to(work)))==p.read_bytes(),p
 targets=[work,*[p.with_name(p.name.removesuffix('-output.tar.gz'))for p in archives]]
 def size(p):return sum(x.lstat().st_blocks*512 for x in p.rglob('*')if stat.S_ISREG(x.lstat().st_mode))
 records=[helpers.remove(p,'completed;exact analysis/key data pushed;original compressed receipts/inputs retained')for p in sorted(targets,key=size,reverse=True)];assert all(records)
 result_after,replayed_after=check(raw,HERE);assert result_after==result and replayed_after==replayed
 total=sum(r['allocated_regular_file_path_bytes']for r in records)
 table(HERE,'retirement',records);table(HERE,'retirement-readback',[dict(pushed_analyses_and_CSVs=published,primary_tables_replayed=expected,packed_outputs=len(archives),normalized_member_readbacks=sum(r['actual_member_byte_readbacks']for r in normalized),allocated_path_bytes_removed=total,compiler_calls=0,KVM_calls=0)])
 (raw/'retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(records=records,normalized=normalized,pushed=published)).encode(),mtime=0))
 state['phase']='pushed;finished service build/duplicate exports retired;packed replay passes';state_path.write_text(json.dumps(state))
 with locked(ROOT)as phase:
  p=HERE/'analysis.md';p.write_text(p.read_text()+'\nAfter exact origin/main analysis/key CSV readback,[retirement](retirement.csv) removes '+str(total)+' allocated regular-file path bytes from the finished owned build and'+str(len(archives))+' duplicate exports,largest first. All'+str(expected)+' primary tables replay afterward fromthe original packed KVM receipts. Compressed failed/control outputs,actual inputs andfrozen readers remain;canonical assets areuntouched. [Readbacks](retirement-readback.csv).\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';s=status.read_text();s=s.replace('One active census andone service-study build,each<3GB;service pricing pending.','Service study build/duplicate exports retired '+str(total)+' allocated path bytes after push;'+str(expected)+' tables replay. One active census build<3GB remains.');status.write_text(s)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [HERE/'analysis.md',HERE/'retirement.csv',HERE/'retirement-readback.csv',status]],note='WK removed pushed service build and'+str(len(archives))+' duplicate exports,largest first:'+str(total)+' allocated regular-file path bytes;'+str(expected)+' packed primary tables replay afterward. Original compressed failed/control/primary receipts andactual inputs retained;canonical IR/BTF/images untouched.')
 print(json.dumps(dict(removed_path_bytes=total,primary_tables_replayed=expected)),flush=True)
if __name__=='__main__':main()
