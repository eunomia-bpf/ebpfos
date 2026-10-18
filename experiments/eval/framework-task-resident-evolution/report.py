"""Read the exact shared tar/dup3 workload with the common version protocol."""
from pathlib import Path
import importlib.util,sys
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('file_measurement',HERE.parent/'framework-task-file/report.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
if __name__=='__main__':module.report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()if len(sys.argv)>2 else HERE)
