"""Retire remaining inactive, pushed, archive-only WK scopes."""
from pathlib import Path
import csv,gzip,hashlib,json,shutil,subprocess,zipfile
from retire import ROOT,HERE,AUDIT,inactive,git,table

def main():
 assert not(HERE/'archive-retirement.csv').exists()
 candidates=[]
 for root in (ROOT/'results').glob('wk-*'):
  if not root.is_dir()or root.is_symlink():continue
  items=list(root.iterdir())
  if len(items)==1 and items[0].name=='replay-inputs.zip':candidates.append(root)
 candidates.sort(key=lambda p:(p/'replay-inputs.zip').stat().st_size,reverse=True)
 inactive(candidates)
 endpoint=git('rev-parse','origin/main').decode().strip()
 evidence=[];records=[]
 for root in candidates:
  relative=str(root.relative_to(ROOT));payload=root/'replay-inputs.zip'
  search=subprocess.run(['rg','-l','-F',relative,'docs/history/wk-runs','experiments','--glob','*.md'],cwd=ROOT,capture_output=True,text=True)
  assert search.returncode in (0,1)
  reports=[ROOT/name for name in search.stdout.splitlines()if Path(name).name=='analysis.md']
  # A completed original analysis and its adjacent extracts, not an unrelated
  # later reference, must actually be pushed. Retain ambiguous scopes.
  source=None;checked=[]
  for report in sorted(reports):
   tables=sorted(report.parent.rglob('*.csv'))
   if not tables:continue
   observed=[]
   for p in [report,*tables]:
    rel=str(p.relative_to(ROOT))
    q=subprocess.run(['git','show',endpoint+':'+rel],cwd=ROOT,capture_output=True)
    if q.returncode or q.stdout!=p.read_bytes():break
    observed.append(dict(raw=relative,path=rel,endpoint=endpoint,bytes=len(q.stdout),sha256=hashlib.sha256(q.stdout).hexdigest(),pushed_readback='equal'))
   else:source=report;checked=observed;break
  s=payload.stat()
  record=dict(path=relative,archive_bytes=s.st_size,allocated_regular_file_path_bytes=s.st_blocks*512,source_analysis=str(source.relative_to(ROOT))if source else'',archive_CRC='',removed=False,reason='')
  if source is None:
   record['reason']='retain: original analysis/adjacent CSV publication not established';records.append(record);continue
  with zipfile.ZipFile(payload)as z:
   assert z.testzip()is None,relative
   member_count=len(z.infolist())
  record['archive_CRC']='pass;'+str(member_count)+' members'
  evidence.extend(checked)
  records.append(record)
 table('archive-published-evidence',evidence)
 table('archive-plan',records)
 inactive(candidates)
 for row in records:
  if not row['source_analysis']:continue
  shutil.rmtree(ROOT/row['path'])
  row['removed']=not(ROOT/row['path']).exists()
  row['reason']='pushed completed analysis/CSV; no active argv/fd/build alias; historical deep replay retired'
 table('archive-retirement',records)
 with gzip.open(AUDIT/'archive-retirement.json.gz','wt')as f:json.dump(dict(endpoint=endpoint,rows=records),f)
 print(json.dumps(dict(removed=sum(r['removed']for r in records),retained=sum(not r['removed']for r in records),allocated_path_bytes=sum(r['allocated_regular_file_path_bytes']for r in records if r['removed']),evidence_files=len(evidence))))

if __name__=='__main__':main()
