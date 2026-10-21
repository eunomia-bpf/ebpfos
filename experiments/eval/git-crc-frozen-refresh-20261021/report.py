#!/usr/bin/env python3
"""Retain actual compiler/guest failures and the original agent cost scope."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE
 spec=importlib.util.spec_from_file_location('frozen_crc_base',HERE.parent/'git-crc-latest-agent-20261020/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,destination)
 with(destination/'results.csv').open()as stream:rows=list(csv.DictReader(stream))
 for label,folder in [('current',raw),('prior',Path(json.loads(gzip.decompress((raw/'rerun-plan.json.gz').read_bytes()))['reference_run']))]:
  for path in sorted(folder.glob('*-command.json.gz')):
   command=json.loads(gzip.decompress(path.read_bytes()))
   if'image_sha256'in command:rows.append(dict(kind='guest_image',arm=label,metric=path.name,value=command['image_sha256'],source=str(path.relative_to(ROOT))))
 decisions=[r for r in rows if r['kind']=='decision'];counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'};state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()))
 span=lambda key:f'{min(float(r[key])for r in decisions):.3f}–{max(float(r[key])for r in decisions):.3f}'
 seconds=lambda key:f'{min(float(r[key])for r in decisions)/1e9:.1f}–{max(float(r[key])for r in decisions)/1e9:.1f}'
 if decisions:
  outcome=f'Proposal job-time savings are {span("gain_percent")}% versus compiled original and {span("unchanged_gain_percent")}% versus unchanged replacement; keeps {counts["keeps"]}/2. Selected future jobs cost {span("future_ratio_native_source")}x native-source and {span("future_ratio_native_zlib")}x native-zlib. Charged elapsed prefixes are {seconds("fee_ns")}s; projected 4096-job credits are {seconds("projected_credit_ns")}s.'
 else:outcome='Stopped at '+state.get('error','actual failure retained')+'; no new benefit or keep.'
 text=f'Frozen-compiler CRC replay: {outcome} {counts["KVM_boots"]} real KVM attempts, {counts["checked_Git_jobs"]:,} exact Git checks and {counts["checked_CRC_boundaries"]} CRC boundaries. Same original Linux source, four-byte slicing proposal, 2MiB pack and 5%/24-of-32 two-control rule; no newly authored proposal. Original elapsed authoring prefix includes intervening wall time; conservative cost replay, with setup/reporting/billing exclusions retained in the CSV. Public userspace-zlib adapter and hook-free linked BPF components; historical compiler prices and guest images stay labeled, shared-host differences are descriptive. No WK idiom fix, verifier change or full-eBPF-kernel benefit claim; canonical generic extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000 and len(text.strip().splitlines())==1
 (destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-frozen-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
