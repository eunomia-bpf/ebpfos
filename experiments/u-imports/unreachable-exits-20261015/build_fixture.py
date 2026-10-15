"""Build a defined-branch control and independent C oracle."""
from pathlib import Path
import gzip,json,shlex,subprocess
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-unreachable-exits-20261015';R=ROOT/'results/u-unreachable-exits-20261015';I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
def llvm(*args):return shlex.split(subprocess.check_output(['llvm-config-18',*args],text=True))
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/('fixture-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
run('build',['clang++-18','-O0',*llvm('--cxxflags'),'-std=c++17',H/'fixture.cpp','-o',B/'fixture',*llvm('--ldflags','--system-libs','--libs','all')])
run('source',[B/'fixture',B/'fixture-before.bc']);print(run('lower',[B/'lower',B/'fixture-before.bc',B/'fixture-after.bc']),flush=True)
for arm in ['before','after']:run(arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
(B/'fixture.fields').write_text('function\tbtf_id\toffset\tsize\n')
run('native-object',['clang-18','-O2','-c',H/'native.c','-o',B/'native.o'])
run('native-executor',['clang++-18','-O2','-static','-DNATIVE',H/'execute.cpp',B/'native.o','-o',B/'execute-native'])
for name in ['field_authority','field_authority_load']:
 run(name,['clang-18','-O2','-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',B/(name+'.o')])
run('bpf-executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),H/'execute.cpp',B/'field_authority.o',B/'field_authority_load.o',I/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'execute-bpf'])
