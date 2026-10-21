#!/usr/bin/env python3
"""Read current total request windows without recompiling or booting guests."""
import argparse,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-compiler-refresh-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();source=a.source_run.resolve()
 spec=importlib.util.spec_from_file_location('window_capture',HERE.parent/'witnessed-request-windows-20261021/run.py');capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)
 plan=dict(selected_before_read_ns=time.time_ns(),source_run=str(source),method='post-hoc current measured request windows; no new execution or estimated crossover',fixtures=capture.capture_windows(out,dict(cohort=source)))
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()));(out/'source.csv.gz').write_bytes((source/'report.csv.gz').read_bytes())
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(argv,cwd=ROOT,check=True)
if __name__=='__main__':main()
