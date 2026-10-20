#!/usr/bin/env python3
"""Compare clock brackets and paired differences, preserving prior HPET evidence."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE
 state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()))
 if not state['complete']:raise ValueError('kernel-clock run incomplete; raw failure retained')
 spec=importlib.util.spec_from_file_location('kernel_clock_paired_reader',HERE.parent/'witnessed-tnum-paired-20261020/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,destination)
 rows=list(csv.DictReader((destination/'results.csv').open()));prior=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'prior-hpet.csv.gz').read_bytes()).decode())));rows.extend(dict(r,kind='hpet_'+r['kind'],evidence='earlier HPET KVM run; descriptive clock comparison')for r in prior if r['kind']in ['call_price','paired_difference','count'])
 for copy in [1,2]:
  with gzip.open(raw/f'copy-{copy}/repeat-probe.csv.gz','rt')as f:rows.extend(dict(r,kind='test_api_repeat',copy=copy)for r in csv.DictReader(f))
 clocks=[r for r in rows if r['kind']=='clock_context'];prices=[r for r in rows if r['kind']=='call_price'];effects=[r for r in rows if r['kind']=='paired_difference'];ratio=[float(r['ratio'])for r in effects if r['arm']=='latest'];delta=[float(r['ns_per_call'])for r in effects if r['arm']=='latest'];wins=[r['positive_blocks']for r in effects if r['arm']=='latest'];controls=[r for r in effects if r['arm']=='older-copy']
 bracket=[float(r['zero_bracket_ns'])for r in prices];oldbracket=[float(r['zero_bracket_ns'])for r in prior if r['kind']=='call_price'];span=lambda arm:(min(float(r['ns_per_call'])for r in prices if r['arm']==arm),max(float(r['ns_per_call'])for r in prices if r['arm']==arm));latest=span('latest');older=span('older');native=span('native')
 for label,arm in [('latest','latest'),('duplicate','older-copy')]:
  for current in [r for r in effects if r['arm']==arm]:
   old=next(r for r in prior if r['kind']=='paired_difference'and r['arm']==arm and r['copy']==current['copy']);rows.append(dict(kind='clock_comparison',copy=current['copy'],arm=arm,metric='paired_difference_IQR_width_ns',value=float(current['q75'])-float(current['q25']),hpet=float(old['q75'])-float(old['q25']),scope='separate clock runs,unchanged objects and request recipe; shared-host effects remain'))
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=s.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 pieces=[]
 for context in clocks:
  copy=context['copy'];part=[r for r in prices if r['copy']==copy];effect=next(r for r in effects if r['copy']==copy and r['arm']=='latest');duplicate=next(r for r in controls if r['copy']==copy);brackets=[float(r['zero_bracket_ns'])for r in part]
  pieces.append(f"copy{copy} {context['selected']}: zero-call bracket {min(brackets):.1f}–{max(brackets):.1f}ns, latest/earlier ratio {float(effect['ratio']):.3f}x ({effect['positive_blocks']}/48 positive blocks), duplicate IQR {float(duplicate['q25']):.3f} to {float(duplicate['q75']):.3f}ns")
 clock_note='Different clocks across guests limit pooled timing conclusions.'if len({r['selected']for r in clocks})>1 else'Both guests use the same selected clock.'
 text=('Kernel-default clock control; '+'; '.join(pieces)+'. '+clock_note+' Two KVM guests check 6,291,456 requests/1,024 boundaries; six stock-JIT source calls remain. Compiled/native objects and input recipe match the earlier HPET trial. Stock syscall-test repeat=2 results are retained; source inspection also rejects duration/repeat. Prices include recipe/loop/sum; shared-host effects remain. Coverage 18/279; generic extensions/cap 2048 versus upstream 256, budget unchanged. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-clock-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
