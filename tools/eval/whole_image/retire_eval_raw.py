"""Retire one explicitly named inactive WK raw corpus after exact evidence push."""
from pathlib import Path
import argparse,gzip,importlib.util,io,json,sys,tarfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).parent))
from publication import git,locked,submit_locked
from runtime.measure.measurement import table
spec=importlib.util.spec_from_file_location('retirement_helpers',ROOT/'experiments/eval/named-file-costs/retire.py');helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

def pushed_extracts(root,out):
 root,out=Path(root),Path(out)
 wanted={str(p.relative_to(root)):p for p in out.rglob('*')if p.is_file()and(p.suffix=='.csv'or p.name.endswith('analysis.md'))}
 assert wanted and any(p.name=='analysis.md'for p in wanted.values())
 checked=set();data=git(root,'archive','--format=tar','origin/main','--',str(out.relative_to(root)))
 with tarfile.open(fileobj=io.BytesIO(data))as archive:
  for member in archive:
   if member.isfile()and member.name in wanted:
    assert archive.extractfile(member).read()==wanted[member.name].read_bytes(),member.name;checked.add(member.name)
 assert checked==set(wanted)and len(checked)>1
 return checked

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--analysis',type=Path,required=True);p.add_argument('--receipt-root',type=Path,required=True);a=p.parse_args()
 raw=ROOT/a.raw;out=ROOT/a.analysis;receipt_root=ROOT/a.receipt_root
 assert raw.parent==ROOT/'results'and raw.name.startswith('wk-')and not raw.name.startswith('wk-open-image-')and raw.name!='wk-cache'
 wanted={str(p.relative_to(ROOT)):p for p in out.rglob('*')if p.is_file()and(p.suffix=='.csv'or p.name.endswith('analysis.md'))}
 assert any(p.name=='analysis.md'and str(a.raw)in p.read_text()for p in wanted.values())
 checked=pushed_extracts(ROOT,out)
 record=helpers.remove(raw,'inactive scoped raw;all analyses andrecursive key CSVs exactly pushed;committed extracts retained')
 assert record
 table(out,'raw-retirement',[record]);table(out,'raw-retirement-readback',[dict(pushed_analysis_and_CSVs=len(checked),raw_directory=str(a.raw),active_readers=0,new_compiler_calls=0,new_KVM_calls=0,scope='exact origin/main byte readback before deletion;historical packed replay data remains committed;raw replay now unavailable')])
 receipt=dict(record=record,pushed_tables=sorted(checked),new_compiler_calls=0,new_KVM_calls=0)
 (receipt_root/('retired-'+raw.name+'.json.gz')).write_bytes(gzip.compress(json.dumps(receipt).encode(),mtime=0))
 with locked(ROOT)as phase:
  analysis=out/'analysis.md';analysis.write_text(analysis.read_text()+'\nA later WK step retires this entire inactive raw corpus after exact origin/main readback of all '+str(len(checked))+' recursive analyses/key CSVs and no active readers. [Raw retirement](raw-retirement.csv) removes '+str(record['allocated_regular_file_path_bytes'])+' allocated regular-file path bytes. The earlier compressed receipts cited above are now deleted;committed analyses,source andextracts remain,including the earlier packed replay results. A new raw replay isno longer available. No new execution isclaimed. Removal receipt: `'+str(a.receipt_root)+'/retired-'+raw.name+'.json.gz`. [Readback](raw-retirement-readback.csv).\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';s=status.read_text();s=s.replace('Latest two full corpora retained;canonical inputs borrowed.','Latest two full corpora retained;canonical inputs borrowed. Inactive '+raw.name+' raw retired '+str(record['allocated_regular_file_path_bytes'])+' allocated path bytes after pushed recursive data checks.');status.write_text(s)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [analysis,out/'raw-retirement.csv',out/'raw-retirement-readback.csv',status,Path(__file__)]],note='WK removed inactive pushed scoped raw '+raw.name+',largest first:'+str(record['allocated_regular_file_path_bytes'])+' allocated regular-file path bytes after '+str(len(checked))+' exact recursive origin/main analyses/CSV readbacks andzero active readers. Historical source/extracts/replay receipts remain committed;two full censuses,active scoped study andcanonical assets untouched.')
 print(json.dumps(record),flush=True)
if __name__=='__main__':main()
