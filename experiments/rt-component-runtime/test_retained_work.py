#!/usr/bin/env python3
"""Root build members cannot be replaced by same-named diagnostic/guest files."""
import io,json,tarfile,tempfile,gzip
from pathlib import Path
from run_minmax import retained_work_members,restore_compiler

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
  bundle=d/'bundle';bundle.mkdir();record={'lowering_stages':[['types',['types'],'pass']]}
  for namespace in ('compiler','runtime-compiler'):(bundle/(namespace+'-record.json.gz')).write_bytes(gzip.compress(json.dumps(record).encode()))
  with tarfile.open(bundle/'work.tar.gz','w:gz') as t:
   for name,data in [('work/compiler/types.so',b'component types'),('work/runtime-compiler/types.so',b'runtime types'),('work/diagnostic/compiler/types.so',b'wrong component'),('work/diagnostic/runtime-compiler/types.so',b'wrong runtime')]:
    m=tarfile.TarInfo(name);m.size=len(data);t.addfile(m,io.BytesIO(data))
  for namespace,expected in [('compiler',b'component types'),('runtime-compiler',b'runtime types')]:
   restored=d/namespace;restore_compiler(bundle,restored,namespace=namespace);assert (restored/'types.so').read_bytes()==expected
  # WK retires the original build immediately after publication. An evaluator
  # still needs the exact extractor as well as plugins from the compressed run.
  frozen=d/'frozen';(frozen/'compiler').mkdir(parents=True)
  (frozen/'identity.json.gz').write_bytes(gzip.compress(json.dumps(record).encode()))
  for name,data in [('types.so',b'measured pass'),('units',b'measured extractor')]:
   (frozen/'compiler'/(name+'.gz')).write_bytes(gzip.compress(data))
  with tarfile.open(d/'frozen.tar.gz','w:gz')as archive:archive.add(frozen,arcname='frozen')
  for source,label in [(frozen,'direct'),(d/'frozen.tar.gz','archived')]:
   destination=d/label;restore_compiler(source,destination,additional=('units',))
   assert (destination/'units').read_bytes()==b'measured extractor'
   assert (destination/'types.so').read_bytes()==b'measured pass'
   assert sorted(path.name for path in destination.iterdir())==['types.so','units']
 print(json.dumps(dict(direct_and_nested_archives=2,root_members=4,distinct_compiler_namespaces=2,missing_root_refusals=2,duplicate_basename_cannot_replace_root=True,scope='host artifact reader diagnostic')))
if __name__=='__main__':main()
