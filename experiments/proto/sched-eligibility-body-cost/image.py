#!/usr/bin/env python3
"""Reuse the previous diagnostic-image link, with these native callers."""
from pathlib import Path
import importlib.util
HERE=Path(__file__).resolve().parent
p=HERE.parent/'sched-linked-body-cost/image.py'
spec=importlib.util.spec_from_file_location('image',p)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.HERE=HERE
if __name__=='__main__':module.main()
