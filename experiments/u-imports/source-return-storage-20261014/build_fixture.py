"""Build one private returned-record control and its separate native oracle."""
from pathlib import Path
import gzip,json,shlex,subprocess
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-source-return-storage-20261014';R=ROOT/'results/u-source-return-storage-20261014';I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
def llvm(*args):return shlex.split(subprocess.check_output(['llvm-config-18',*args],text=True))
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/('fixture-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
run('build',['clang++-18','-O0',*llvm('--cxxflags'),'-std=c++17','-I'+str(B/'source'),'-I'+str(ROOT/'kernel/tools/lib'),H/'return_fixture.cpp','-o',B/'return-fixture',*llvm('--ldflags','--system-libs','--libs','all'),I/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd'])
run('source',[B/'return-fixture',I/'vmlinux',B/'pair.bc'])
run('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'pair.bc','-o',B/'pair.o'])
for arm,tool in [('before','field-tool-verified'),('after','field-tool')]:
 run(arm+'-fields',[B/tool,'--input',B/'pair.bc','--btf',I/'vmlinux','--table',B/(arm+'.scalar'),'--load-table',B/(arm+'.fields'),'--report',B/(arm+'.sites')])
 print(arm,(B/(arm+'.fields')).read_text(),flush=True)
run('native-object',['clang-18','-O2','-c',H/'return_native.c','-o',B/'pair-native.o'])
run('native-executor',['clang++-18','-O2','-static','-DNATIVE',H/'return_execute.cpp',B/'pair-native.o','-o',B/'pair-native'])
for name in ['field_authority','field_authority_load']:
 run(name,['clang-18','-O2','-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',B/(name+'.o')])
run('bpf-executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),H/'return_execute.cpp',B/'field_authority.o',B/'field_authority_load.o',I/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'pair-bpf'])
