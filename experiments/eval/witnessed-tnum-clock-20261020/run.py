#!/usr/bin/env python3
"""Retain the kernel-selected clock for the unchanged interleaved caller experiment."""
import argparse,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-tnum-20261020-03');p.add_argument('--hpet-run',type=Path,default=ROOT/'results/wk-witnessed-tnum-paired-20261020-01');a=p.parse_args();out=a.out.resolve();plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(a.source_run.resolve()),hpet_run=str(a.hpet_run.resolve()),clock='kernel-selected; record before/after, never force a source',scope='same compiled objects,native objects,48 blocks/24 orders,64-request bursts,counts0/4/16/64 and4096 replays; change only clock selection; clock-copy comparison is across guests on a shared host')
 command=[sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/run.py'),'--out',str(out),'--source-run',str(a.source_run.resolve()),'--kernel-clock','--report-dir',str(ROOT/'.build/wk-whole-kernel/tnum-clock-derived'/out.name)]
 result=subprocess.run(command,cwd=ROOT)
 (out/'clock-plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()));(out/'clock-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));(out/'prior-hpet.csv.gz').write_bytes((a.hpet_run/'report.csv.gz').read_bytes())
 spec=importlib.util.spec_from_file_location('tnum_clock_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
