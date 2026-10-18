"""Apply the retained PID-driver checks to shared-framework KVM outputs."""
from pathlib import Path
import importlib.util,sys
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('kernel_calls',ROOT/'experiments/eval/kernel-call-costs/report.py')
checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
def report(raw,out):return checks.report(raw,out,execution='kvm')
if __name__=='__main__':report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
