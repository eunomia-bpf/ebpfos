"""Run the committed session through the public measurement pipeline."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measure import run_plan
if __name__=='__main__':
 state=json.loads((ROOT/'.build/wk-whole-kernel/framework-evolution-current.json').read_text());here=Path(__file__).resolve().parent
 run_plan(json.loads((here/'session.json').read_text()),here,Path(state['build']),Path(state['raw']))
