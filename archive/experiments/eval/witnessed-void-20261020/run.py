#!/usr/bin/env python3
"""Price witnessed no-op calls and inspect their ordinary native/stock-JIT callers."""
import argparse,importlib.util,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(add_help=False);p.add_argument('--out',type=Path,required=True);a,_=p.parse_known_args()
subprocess.run([sys.executable,str(here.parent/'witnessed-pure-20261020/run.py'),'--pure-void','--report-dir',str(here),*sys.argv[1:]],check=True)
spec=importlib.util.spec_from_file_location('void_call_audit',here/'audit.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit);audit.audit(a.out.resolve())
spec=importlib.util.spec_from_file_location('void_call_report',here.parent/'witnessed-pure-20261020/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(a.out.resolve(),report_dir=here)
