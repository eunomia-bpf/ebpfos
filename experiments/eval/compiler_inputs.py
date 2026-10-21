"""Borrow canonical data; restore only small, immutable measured compiler tools."""
import gzip,json
from pathlib import Path
from run_minmax import restore_compiler,packed
ROOT=Path(__file__).resolve().parents[2]
def freeze_compiler(requested,work,*,include_linker=False):
 census=requested if(requested/'identity.json.gz').is_file()else ROOT/'results'/('wk-'+requested.name)
 compiler=work/'compiler'
 identity=restore_compiler(census,compiler,include_linker=include_linker,additional=('units',))
 packed(work.parent/'compiler-record.json.gz',json.dumps(identity).encode())
 return compiler,identity,census
