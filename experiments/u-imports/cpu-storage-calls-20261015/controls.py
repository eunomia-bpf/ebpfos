from pathlib import Path
import sys,gzip,subprocess,json
sys.path.insert(0,str(Path(__file__).resolve().parent));from prepare import ROOT,B,R,env,run
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
(B/'control.bc').write_bytes(gzip.decompress((R/'12010-before.bc.gz').read_bytes()))
run('control-build',['clang++-18','-O0',*flags,'-std=c++17','-I'+str(B/'source/tools/componentizer/native_set'),'-Ikernel/tools/lib','-Ikernel/tools/include',ROOT/'tools/componentizer/native_set/test_cpu_storage_calls.cpp',ROOT/'.build/p-native-next-layer-bulk-20261014/image/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'controls'])
print(run('controls',[B/'controls',B/'control.bc']))
