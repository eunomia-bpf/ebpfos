"""Run all four arms through the shared named measurement framework."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measure import run_plan
state=json.loads((ROOT/'.build/wk-whole-kernel/named-file-costs-current.json').read_text())
run_plan(json.loads((HERE/'session.json').read_text()),HERE,Path(state['build']),Path(state['raw']))
state['phase']='four KVM boots complete; extraction pending'
(ROOT/'.build/wk-whole-kernel/named-file-costs-current.json').write_text(json.dumps(state))
