#!/usr/bin/env python3
"""Reuse the checked derived-input publication reader for this source frontier."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry_finish',HERE.parent/'ready-entry-round4/finish.py')
finish=importlib.util.module_from_spec(spec);spec.loader.exec_module(finish)
finish.HERE=HERE
finish.STATE=finish.ROOT/'.build/wk-whole-kernel/ready-entry-round6-current.json'
if __name__=='__main__':finish.main()
