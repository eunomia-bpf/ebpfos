#!/usr/bin/env python3
"""Attribute the actual entry logs with the shared scoped-entry reporter."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry_report',HERE.parent/'ready-entry-round3/report.py')
report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
report.HERE=HERE
_original_cold_stop=report.cold_stop
def cold_stop(row):
 import json
 message=json.loads(row['diagnostic']).get('saved_stage_stop','')
 if message=='LLVM ERROR: native inline frames require EBPFOS_NATIVE_INLINE_IR':
  return 'native_entry: native inline source input missing','WK'
 if message=='image-link: CPU root use needs symbolic source emission':
  return 'native_entry: CPU root requires symbolic source emission','U/P'
 return _original_cold_stop(row)
report.cold_stop=cold_stop
if __name__=='__main__':report.main()
