#!/usr/bin/env python3
"""Apply the common checked-entry intake to the next cached census frontier."""
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry_runner',HERE.parent/'ready-entry-round3/run.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
runner.HERE=HERE
runner.STATE=runner.ROOT/'.build/wk-whole-kernel/ready-entry-round4-current.json'
runner.BASE=runner.ROOT/'results/wk-scheduler-bulk-bindings-20261017T184208Z/entry-round3'
runner.RUN_PREFIX='wk-ready-entry-round4'

if __name__=='__main__':runner.main()
