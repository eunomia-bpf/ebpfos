"""Compatibility arm entry point; named measurement lives in runtime.measure.measure."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measure import run_plan,ARMS
STATE=ROOT/'.build/wk-whole-kernel/named-measure-current.json'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('arm',choices=ARMS);a=p.parse_args()
 s=json.loads(STATE.read_text());build=Path(s['build'])
 names=['function-link', 'manager.o', 'v2-f0.o', 'f10.fields', 'count-observer.o', 'count-plan.json', 'catalog.json', 'function-measure', 'plan.json', 'call-batch', 'crypto-client', 'libsodium.so.23', 'libc.so.6', 'ld-linux-x86-64.so.2']
 plan=dict(image=s['image'],files={n:str(build/n)for n in names},controller='function-link',manager='manager.o',catalog='catalog.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/count-plan.json',RT_LINK_COUNT_OBJECT='/count-observer.o'))
 run_plan(plan,ROOT,build,Path(s['raw']),a.arm,execution_directory='kvm')
if __name__=='__main__':main()
