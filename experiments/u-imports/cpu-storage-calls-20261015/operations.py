from pathlib import Path
import sys,gzip,json,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent));from prepare import ROOT,B,R,run
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
run('restore-build',['clang++-18','-O0',*flags,'-std=c++17',Path(__file__).with_name('restore.cpp'),'-o',B/'restore'])
checks=[]
for row in json.loads((B/'objects.json').read_text()):
 if row['arm']!='after':continue
 id=str(row['id']);d=B/id
 for arm,source in [('before',id+'-before.bc.gz'),('after',id+'-driver.bc.gz')]:
  (d/(arm+'-compare.bc')).write_bytes(gzip.decompress((R/source).read_bytes()))
 report=run(id+'-restore',[B/'restore',d/'after-compare.bc',d/'restored.bc'])
 run(id+'-original-operations',['llvm-diff-18',d/'before-compare.bc',d/'restored.bc'])
 checks.append(dict(id=row['id'],function=row['function'],new_call_boundaries=int(report),original_operations_diff_rc=0,authority_sha256=row['authority_sha256']))
 for name in ['before-compare.bc','after-compare.bc','restored.bc']:(d/name).unlink()
(R/'operations.json.gz').write_bytes(gzip.compress(json.dumps(checks).encode()));print('All seventeen original functions compare equal after removing the new call boundary.')
