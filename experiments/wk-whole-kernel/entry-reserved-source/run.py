#!/usr/bin/env python3
"""Use the common entry linker on a later image while retaining source BTF."""
import argparse,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('entry_runner',HERE.parent/'entry-inline-source/run.py');runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
runner.HERE=HERE;runner.STATE=ROOT/'.build/wk-whole-kernel/entry-reserved-source-current.json'
runner.IMAGE=ROOT/'results/rt-link-gap-20261018-01/reservations-fixed/execution-image'
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','run','collect']);a=p.parse_args();s=json.loads(runner.STATE.read_text());w=Path(s['build'])/'entry';raw=Path(s['raw'])/'entry'
 {'prepare':runner.prepare,'run':runner.runtime,'collect':runner.collect}[a.step](s,w,raw)
