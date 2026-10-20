#!/usr/bin/env python3
"""Charge a larger Git workload to the existing CRC search, with unchanged horizon."""
import argparse,datetime,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-agent-20261020-07');p.add_argument('--profile-run',type=Path,default=ROOT/'results/wk-git-crc-scale-20261020-01');p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T153528Z');a=p.parse_args();source=a.source_run.resolve();profile=a.profile_run.resolve();out=a.out.resolve()
 plan=json.loads(gzip.decompress((source/'plan.json.gz').read_bytes()));prior=json.loads(gzip.decompress((source/'prior-attempts.json.gz').read_bytes()));authoring=datetime.datetime.fromtimestamp(plan['authoring_start_ns']/1e9,datetime.timezone.utc).isoformat()
 command=[sys.executable,str(HERE.parent/'git-crc-agent-20261020/run.py'),'--out',str(out),'--compiler',str(a.compiler.resolve()),'--source-run',str(source),'--authoring-start',authoring,'--object-bytes','65536','--report-dir',str(HERE)]
 for path in [*[r['raw']for r in prior],str(source)]:command+=['--prior-run',path]
 selection=dict(selected_before_run_ns=time.time_ns(),object_bytes=65536,objects=32,profile_run=str(profile),source_run=str(source),horizon=4096,reason='The predeclared overhead curve showed a larger-workload proposal gain. Test the same 4096-job charged decision on its 2MiB pack; do not extend the horizon. All elapsed wall since the original CRC authoring prefix remains charged, including this profile and prior completed evaluations. Earlier pre-prefix history, reporting and billing remain excluded.',argv=command)
 result=subprocess.run(command,cwd=ROOT)
 (out/'selection.json.gz').write_bytes(gzip.compress(json.dumps(selection,indent=2).encode()));(out/'large-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 # Keep the inherited report short while making the post-profile workload
 # choice and unchanged charge explicit in the same paragraph and CSV.
 from importlib.util import spec_from_file_location,module_from_spec
 spec=spec_from_file_location('large_crc_report',HERE/'report.py');reader=module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
