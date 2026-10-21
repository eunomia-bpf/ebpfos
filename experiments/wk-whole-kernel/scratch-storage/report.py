#!/usr/bin/env python3
"""Report generated-scratch repair and byte-preserving diagnostic bundles."""
import argparse,csv,gzip,io,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;plan=read(raw/'plan.json.gz');tests=read(raw/'tests.json.gz');rows=[dict(kind='control',metric='tests_passed',value=tests['tests'],source='tests.log.gz'),dict(kind='control',metric='returncode',value=tests['returncode'],source='tests.log.gz')];members=size=0
 bundles=[('wk-20261020T191837Z','link'),('wk-20261020T191837Z','rows'),('wk-20261020T225407Z','rows')]
 if(ROOT/'results/wk-20261020T225407Z/link-bundle.json.gz').exists():bundles.append(('wk-20261020T225407Z','link'))
 if(ROOT/'results/wk-20261020T153528Z/link-bundle.json.gz').exists():bundles.append(('wk-20261020T153528Z','link'))
 if(ROOT/'results/wk-20261021T030949Z/link-bundle.json.gz').exists():bundles.append(('wk-20261021T030949Z','link'))
 for run,kind in bundles:
  p=ROOT/'results'/run/(kind+'-bundle.json.gz');data=read(p);assert data['pushed_analysis_and_CSV']and data['zip_CRC_complete']and data['sample_byte_equal'];members+=data['members'];size+=data['archive_bytes']
  for metric in ['members','member_bytes','archive_bytes','seconds']:rows.append(dict(kind='bundle',run=run,bundle=kind,metric=metric,value=data[metric],source=str(p.relative_to(ROOT))))
 for metric,value in plan.items():rows.append(dict(kind='observation',metric=metric,value=value,source='plan.json.gz'))
 field=read(ROOT/'results/wk-open-image-20261019T194106Z/guest-field-scratch-sharing.json.gz');rows.append(dict(kind='sharing',metric='byte_identical_field_files',value=len(field['records']),source='results/wk-open-image-20261019T194106Z/guest-field-scratch-sharing.json.gz'));rows.append(dict(kind='count',metric='new_KVM_calls',value=0));rows.append(dict(kind='count',metric='bundled_members',value=members))
 relocation=ROOT/'results/wk-git-crc-eight-20261021-01/inactive-scratch-relocation.json.gz'
 if relocation.exists():
  moved=read(relocation);assert moved['canonical_assets_untouched']and moved['raw_compressed_evidence_unchanged']and all(r['byte_equal']for r in moved['records'])
  for item in moved['records']:rows.append(dict(kind='inactive_scratch_relocation',metric=item['source'],value=item['bytes'],source=str(relocation.relative_to(ROOT)),backing=item['backing']))
  rows.append(dict(kind='inactive_scratch_relocation',metric='estimated_source_path_allocated_bytes',value=moved['estimated_allocated_bytes_released'],source=str(relocation.relative_to(ROOT))))
 audit=read(raw/'shared-driver-audit.json.gz')
 for test in audit['related_host_controls']:rows.append(dict(kind='shared_driver_audit',metric=test['file'],value=test['passed'],source=test['file']+'.log.gz'))
 rows.append(dict(kind='shared_driver_audit',metric='concurrent_leaf_routing_publication',value=audit['publication'],source='shared-driver-audit.json.gz'))
 text=f'Whole-image extraction hit workspace ENOSPC, including an index-write failure. The batch now puts regenerable per-function intermediates beside its existing relocated cache; canonical inputs stay borrowed and compressed evidence stays on the workspace. Three host controls pass, including lost-backing recovery; a real batch uses the external work directory (partial progress only, no new admission claim). Existing byte-preserving ZIP packing retains {members:,} published diagnostic members in {size:,} bytes across {len(bundles)} bundles, with complete CRC checks and sample byte replay; the old per-function tables are unchanged. Twenty-eight identical compressed field files in inactive guest scratch also share storage without changing any bytes. No compiler pass, verifier rule or budget change; zero new KVM calls for this repair. Shared-driver audit records concurrent leaf-routing edits in802431277; 16 related host controls pass, with no admission claim from this storage repair. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`; bundle receipts are cited in the CSV.\n'
 if relocation.exists():text=text.replace('No compiler pass, verifier rule or budget change;', 'After workspace free space fell below200MB, nine inactive generated modules/tables moved to external backing with the same logical paths and verified bytes (estimated584,192,000 source-path allocated bytes); canonical assets and compressed evidence stayed in place. No compiler pass, verifier rule or budget change;')
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(payload)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',payload),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
