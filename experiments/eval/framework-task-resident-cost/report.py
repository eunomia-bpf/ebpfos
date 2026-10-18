"""Reuse the file workload's functional reader for the resident-switch protocol."""
from pathlib import Path
import importlib.util,sys
HERE=Path(__file__).resolve().parent
path=HERE.parent/'framework-task-file/report.py'
spec=importlib.util.spec_from_file_location('shared_file_workload_report',path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
if __name__=='__main__':module.report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve() if len(sys.argv)>2 else HERE)
