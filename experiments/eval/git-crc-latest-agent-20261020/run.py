#!/usr/bin/env python3
"""Repeat the fixed 2MiB Git agent decision after compiler changes."""
import argparse,datetime,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T191837Z');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-agent-20261020-07');p.add_argument('--reference-run',type=Path,default=ROOT/'results/wk-git-crc-large-agent-20261020-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();source=a.source_run.resolve();reference=a.reference_run.resolve();out=a.out.resolve()
 old=json.loads(gzip.decompress((source/'plan.json.gz').read_bytes()));authoring=datetime.datetime.fromtimestamp(old['authoring_start_ns']/1e9,datetime.timezone.utc).isoformat();prior=json.loads(gzip.decompress((source/'prior-attempts.json.gz').read_bytes()))
 command=[sys.executable,str(HERE.parent/'git-crc-agent-20261020/run.py'),'--out',str(out),'--compiler',str(a.compiler.resolve()),'--source-run',str(source),'--authoring-start',authoring,'--object-bytes','65536','--report-dir',str(ROOT/'.build/wk-whole-kernel/git-crc-latest-derived'/out.name)]
 for path in [*[r['raw']for r in prior],str(source),str(reference)]:command+=['--prior-run',path]
 plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(source),reference_run=str(reference),compiler=str(a.compiler.resolve()),object_bytes=65536,objects=32,horizon=4096,scope='same four-byte proposal and 2MiB Git workload; rerun full compiler pipeline after snapshot changes; fixed decision rule and original authoring prefix remain; reference timings descriptive across shared-host runs',argv=command)
 result=subprocess.run(command,cwd=ROOT)
 (out/'rerun-plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()));(out/'rerun.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));(out/'prior-report.csv.gz').write_bytes((reference/'report.csv.gz').read_bytes())
 import importlib.util
 spec=importlib.util.spec_from_file_location('latest_crc_agent_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out,a.report_dir)
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
