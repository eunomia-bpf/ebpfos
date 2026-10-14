#!/usr/bin/env python3
"""Root build members cannot be replaced by same-named diagnostic/guest files."""
import io,json,tarfile,tempfile
from pathlib import Path
from run_minmax import retained_work_members

def main():
 with tempfile.TemporaryDirectory(prefix='rt-retained-work-') as directory:
  d=Path(directory);run=d/'sample';run.mkdir();buffer=io.BytesIO()
  with tarfile.open(fileobj=buffer,mode='w:gz') as t:
   for name,data in [('work/generated.c',b'actual migration'),('work/schema.o',b'actual schema'),('work/prior-vma/generated.c',b'foreign migration'),('work/compiled-guest/fs/schema.o',b'foreign schema'),('work/diagnostic/absent',b'wrong directory')]:
    m=tarfile.TarInfo(name);m.size=len(data);t.addfile(m,io.BytesIO(data))
  content=buffer.getvalue();(run/'work.tar.gz').write_bytes(content)
  expected={'generated.c':b'actual migration','schema.o':b'actual schema'}
  assert retained_work_members(run,expected)==expected
  for target in (run,d/'sample.tar.gz'):
   if target.suffix=='.gz':
    with tarfile.open(target,'w:gz') as t:
     m=tarfile.TarInfo('sample/work.tar.gz');m.size=len(content);t.addfile(m,io.BytesIO(content))
   assert retained_work_members(target,expected)==expected
   try:retained_work_members(target,('absent',))
   except FileNotFoundError:pass
   else:raise AssertionError('nested basename supplied a missing root member')
 print(json.dumps(dict(direct_and_nested_archives=2,root_members=4,missing_root_refusals=2,duplicate_basename_cannot_replace_root=True,scope='host artifact reader diagnostic')))
if __name__=='__main__':main()
