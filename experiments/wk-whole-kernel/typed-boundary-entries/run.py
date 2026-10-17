#!/usr/bin/env python3
"""Apply the common checked-entry intake to the next cached census frontier."""
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry_runner',HERE.parent/'ready-entry-round3/run.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
runner.HERE=HERE
runner.STATE=runner.ROOT/'.build/wk-whole-kernel/typed-boundary-entries-current.json'
runner.BASE=runner.ROOT/'results/wk-ready-entry-round5-20261017T205536Z'
runner.RUN_PREFIX='wk-typed-boundary-entries'

if __name__=='__main__':runner.main()
