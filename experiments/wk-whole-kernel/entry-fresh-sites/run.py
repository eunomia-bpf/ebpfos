#!/usr/bin/env python3
"""Consume only newly admitted, previously untried source units."""
import argparse,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('entry_runner',HERE.parent/'entry-inline-source/run.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
runner.HERE=HERE;runner.STATE=ROOT/'.build/wk-whole-kernel/entry-fresh-sites-current.json'
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','run','collect']);a=p.parse_args();s=json.loads(runner.STATE.read_text());stage=s.get('work_stage','entry');w=Path(s['build'])/stage;raw=Path(s['raw'])/stage
 {'prepare':runner.prepare,'run':runner.runtime,'collect':runner.collect}[a.step](s,w,raw)
