#!/usr/bin/env python3
"""A missing common Python import is a toolchain failure, not N body refusals."""
import gzip,json,tempfile
from pathlib import Path
from ondemand_prepare import preflight_component
with tempfile.TemporaryDirectory()as temporary:
 directory=Path(temporary);preflight_component(directory)
 assert json.loads(gzip.decompress((directory/'component-preflight.log.gz').read_bytes()).splitlines()[0])['rc']==0
 broken=directory/'component.py';broken.write_text('import absent_component_toolchain_dependency\n')
 try:preflight_component(directory,broken)
 except RuntimeError:
  receipt=gzip.decompress((directory/'component-preflight.log.gz').read_bytes())
  assert b'ModuleNotFoundError'in receipt and b'absent_component_toolchain_dependency'in receipt
 else:raise AssertionError('broken common toolchain was reported usable')
 missing=directory/'register-entry';missing.symlink_to(directory/'retired-tool')
 try:preflight_component(directory,executables=[missing])
 except RuntimeError:
  receipt=json.loads(gzip.decompress((directory/'component-preflight.log.gz').read_bytes()).splitlines()[0])
  assert receipt['missing_executables']==[str(missing)]
 else:raise AssertionError('broken executable symlink was reported usable')
 preflight_component(directory,executables=[Path('/bin/true')])
print('Component preflight: real common entry passes; missing import refuses once')
