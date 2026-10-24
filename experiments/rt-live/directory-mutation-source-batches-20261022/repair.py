#!/usr/bin/env python3
"""Legalize aggregate calls after source providers have been checked and joined."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse-tools',action='store_true');p.add_argument('--phase',default='final-pipeline');a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();kit=w/'result-tools';kit.mkdir(exist_ok=True)
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-1800:],q.stderr[-1200:],flush=True);q.check_returncode()
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','linker','passes','analysis','asmparser'],text=True))
if not a.reuse_tools:run('final-result-imports-build',['clang++-18','-O2',*flags,'-std=c++17','tools/componentizer/component_link/compiled_imports.cpp','-o',kit/'compiled-imports'])
old=Path('/var/tmp/rt-inode-links-source-batches-20261022-01/compiler/read-once-tools')
for path in old.iterdir():
 if path.name!='compiled-imports'and not(kit/path.name).exists():(kit/path.name).symlink_to(path.resolve())
run('final-result-imports-test',['python3','tools/componentizer/component_link/test_source_result_imports.py','--units','/var/tmp/rt-inode-links-source-batches-20261022-01/compiler/read-once-compiler-tools/units','--tool',kit/'compiled-imports','--previous',old/'compiled-imports','--out',w/'final-result-tests'])
for path in(w/'final-result-tests').glob('*'):
 if path.is_file():(r/('final-result-test-'+path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
argv=json.loads(gzip.decompress((r/'caller-pipeline-command.json.gz').read_bytes()))['argv']
phase=r/a.phase;phase.mkdir(exist_ok=True)
for name in ['compiled.json.gz','named-source-manifest.json.gz','source-selection.json.gz','selection.json.gz']:
 source=r/'caller-pipeline'/name
 if source.exists():(phase/name).write_bytes(source.read_bytes())
for flag,val in [('--work',w/a.phase),('--out',phase),('--runtime-tools',kit)]:argv[argv.index(flag)+1]=str(val)
argv+=['--from-phase','verify'];run(a.phase+'-prepare',argv)
(r/(a.phase+'-functions.json.gz')).write_bytes((phase/'prepared.json.gz').read_bytes())
run('source-provider-tests',['python3','-m','unittest','runtime.test_source_providers'])
print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in json.loads(gzip.decompress((r/(a.phase+'-functions.json.gz')).read_bytes()))]),flush=True)
