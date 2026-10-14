from pathlib import Path
import gzip,json,shlex,subprocess,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014';I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
def llvm(*args):return shlex.split(subprocess.check_output(['llvm-config-18',*args],text=True))
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);(R/('pair-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
run('fixture-build',['clang++-18','-O1',*llvm('--cxxflags'),'-std=c++17','-I'+str(B/'source'),'-I'+str(ROOT/'kernel/tools/lib'),H/'width_fixture.cpp','-o',B/'width-fixture',*llvm('--ldflags','--system-libs','--libs','all'),I/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd'])
run('fixture-source',[B/'width-fixture',I/'vmlinux',B/'pair-before.bc'])
assert run('fixture-widths',[B/'widths',B/'pair-before.bc',I/'vmlinux',B/'pair-after.bc']).strip()=='WIDTHS 4'
for arm in ['before','after']:
 run(arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('pair-'+arm+'.bc'),'-o',B/('pair-'+arm+'.o')])
 asm=run(arm+'-asm',['llvm-objdump-18','-d',B/('pair-'+arm+'.o')]);print(arm,asm[:1200],flush=True)
run('source-fields',[B/'field-tool-source-final','--input',B/'pair-before.bc','--btf',I/'vmlinux','--table',B/'pair.scalar','--load-table',B/'pair.fields','--report',B/'pair.sites'])

if '--fixture-only'in sys.argv:raise SystemExit(0)
run('native-object',['clang-18','-O2','-c',H/'width_native.c','-o',B/'pair-native.o'])
run('native-executor',['clang++-18','-O2','-static','-DNATIVE',H/'width_execute.cpp',B/'pair-native.o','-o',B/'pair-native'])
run('bpf-executor',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),H/'width_execute.cpp',B/'field.o',B/'field-load.o',I/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'pair-bpf'])
