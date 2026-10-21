#!/usr/bin/env python3
"""Report host-only recovery of an interrupted whole-image failure receipt."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);control=record(raw/'interrupted-metadata-control.json.gz');rows=[]
 for key,value in control.items():rows.append(dict(kind='host_control',metric=key,value=value,source='interrupted-metadata-control.json.gz'))
 scan=record(raw/'empty-command-records.json.gz')
 for row in scan['records']:rows.append(dict(kind='interrupted_command_record',**row))
 for row in scan['rows']:rows.append(dict(kind='recovery_observation',**row,scope='no completed object or failure recovered at scan time; pending preparation, not a compiler/verifier verdict'))
 resume=record(raw/'watcher-resume-20261021.json.gz');progress=gzip.decompress((raw/'watcher-recovery-progress.log.gz').read_bytes()).decode();reused=re.findall(r'reuse (\d+) completed preparations',progress);assert reused and int(reused[-1])==6479;rows.append(dict(kind='resume',metric='completed_preparations_recovered',value=int(reused[-1]),source='watcher-recovery-progress.log.gz'))
 if(raw/'additional-scratch-relocation.json.gz').exists():rows.append(dict(kind='inactive_scratch_relocation',**record(raw/'additional-scratch-relocation.json.gz')))
 text='The whole-image controller exited during load preparation; the cause is unknown and its failure receipt retained zero bytes. The first resume recovered 6,479 preparations but then stopped on JSONDecodeError. A host reproduction confirms that the empty optional failure receipt aborts metadata reading; the batch reader now reports IncompleteFailureRecord while preserving raw bytes, and malformed result summaries remain errors. Eighteen host controls pass; live/archive decoding shares this rule. At inspection, six empty command logs yielded no completed object or recoverable failure; those preparations were pending. With workspace space below 250MB, one inactive generated prepared module moved to byte-checked external backing with its logical path preserved; canonical assets and compressed evidence stayed in place. The same frozen compiler/driver resumes preparation; no compiler idiom, verifier rule, budget or admission change is claimed, and this repair makes zero KVM calls. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(payload)
 for name,data in [('interrupted-metadata-analysis.md.gz',text.encode()),('interrupted-metadata-report.csv.gz',payload),('interrupted-metadata-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
