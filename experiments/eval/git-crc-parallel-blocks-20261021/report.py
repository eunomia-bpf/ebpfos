#!/usr/bin/env python3
"""Read two-stream block source qualification with the shared fixed decision rule."""
import argparse,contextlib,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('parallel_blocks_qualification_report',HERE.parent/'git-crc-four-steps-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
def report(raw,dest):
 repair=raw/'native-check-harness-repair.json.gz'
 if not repair.exists():
  with contextlib.redirect_stdout(io.StringIO()):reader.report(raw,dest)
  rows=list(csv.DictReader((dest/'results.csv').open()));sizes={}
  for name in ['analysis.md','results.csv']:
   saved=raw/('before-outline-'+name+'.gz')
   if not saved.exists():saved.write_bytes(gzip.compress((dest/name).read_bytes()))
  for arm in ['base','unchanged','proposal']:
   symbols=raw/'compiled'/(arm+'-symbols.log.gz')
   if not symbols.exists():continue
   root=outlined=0
   for line in gzip.decompress(symbols.read_bytes()).decode().splitlines():
    parts=line.split()
    if len(parts)<4 or parts[1]not in ['t','T']:continue
    if parts[0]=='crc32_le':root+=int(parts[-1],16)//8
    elif parts[0].startswith('crc32_le.'):outlined+=int(parts[-1],16)//8
   sizes[arm]=(root,outlined)
   rows.append(dict(kind='CRC_function_symbol_size',arm=arm,instruction_slots=root+outlined,scope=f'public export {root} plus compiler-outlined functions {outlined}; ELF slots, excludes shared checked-read helpers, not JIT bytes or verifier work'))
  text=(dest/'analysis.md').read_text()
  if 'proposal'in sizes and 'base'in sizes:
   root,outlined=sizes['proposal'];old=f' CRC code {sizes["base"][0]}→{root} BPF slots.'
   assert old in text
   text=text.replace(old,f' CRC public/outlined bodies occupy {root}/{outlined} BPF slots ({root+outlined} combined; controls {sum(sizes["base"])}), excluding shared checked-read helpers.')
  decisions=[row for row in rows if row['kind']=='qualification_decision']
  if len(decisions)==2:
   def span(key,scale=1,fmt='.2f'):
    values=[float(row[key])/scale for row in decisions];return format(min(values),fmt)+'–'+format(max(values),fmt)
   prefix=json.loads(gzip.decompress((raw/'current-prefix.json.gz').read_bytes()))['ns']/1e9
   history=json.loads(gzip.decompress((raw/'proposal-plan.json.gz').read_bytes()))['history_charge_ns']/1e9
   counts={row['metric']:row['value']for row in rows if row['kind']=='proposal_count'}
   text=f'Two independent 64-byte CRC streams combine after each 128-byte block, preserving the complete typed export and owned state with 8 KiB tables. CRC bodies occupy {sum(sizes["proposal"])} BPF slots including outlined functions versus {sum(sizes["base"])} for controls; shared read helpers are excluded. Git qualification gains are {span("gain_percent")}%: timing passes {sum(int(row["performance"])for row in decisions)}/2 and cost keeps {sum(int(row["reuse_keep"])for row in decisions)}/2 under the fixed 5%/24-of32 and 8,192-job rules. {counts["actual_KVM_attempts"]} KVM guests check {counts["checked_Git_jobs"]} exact Git jobs/{counts["CRC_boundaries"]} CRC boundaries; proposal jobs {counts["proposal_calibration_jobs"]} qualification/{counts["proposal_future_jobs"]} future. Qualification costs {span("proposal_calibration_native_ratio",fmt=".3f")}x native Linux-source/{span("proposal_calibration_zlib_ratio",fmt=".3f")}x zlib. Host controls pass 25,768 cases after a retained zero-KVM count-assertion repair. Charged authoring/build {prefix:.2f}s includes that attempt; realized savings {span("realized_savings_ns",1e9)}s and accounted net {span("accounted_reuse_net_ns",1e9)}s. Historical {history:,.1f}s remains unpaid; later reporting/billing unpriced. Shared host, captured compiler, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `results/{raw.name}/`.\n'
  fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
  (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
  for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-outline-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
  print(text,flush=True)
  return
 fact=json.loads(gzip.decompress(repair.read_bytes()))
 state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()))
 assert state['KVM_boots']==0 and not state['complete']
 dest.mkdir(parents=True,exist_ok=True)
 rows=[dict(metric=key,value=value)for key,value in fact.items()]
 with (dest/'results.csv').open('w')as stream:
  writer=csv.DictWriter(stream,fieldnames=['metric','value']);writer.writeheader();writer.writerows(rows)
 (dest/'analysis.md').write_text('The first two-stream CRC attempt compiled all three arms, then stopped before KVM because the host checker expected 24,744 cases after adding seven randomized lengths and nine guard-page endings. All 25,768 CRC comparisons passed; exit 8 reported the wrong case-count assertion. The assertion is corrected to 25,768 for the next attempt; this attempt has no admissions, Git timings or application benefit. Its elapsed work remains included in the next attempt’s authoring charge. [CSV](results.csv); raw `results/'+raw.name+'/`.\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir or HERE)
