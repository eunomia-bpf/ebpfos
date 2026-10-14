from pathlib import Path
import tarfile,io,gzip,subprocess,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014';P=ROOT/'results/u-native-trust-contracts-20261014';S=B/'source'
B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(gzip.decompress((P/'compiler-source-before.tar.gz').read_bytes()))) as archive:archive.extractall(S,filter='data')
(S/'tools/componentizer/btf_type_pass.cpp').write_bytes(gzip.decompress((P/'btf_type_pass.cpp.after.gz').read_bytes()))
header=ROOT/'tools/componentizer/native_set/forwarded_trusted_arguments.h';(R/'forwarded_trusted_arguments.h.gz').write_bytes(gzip.compress(header.read_bytes()))
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
for arm,data in [('before',gzip.decompress((P/'forwarded_trusted_arguments.h.gz').read_bytes())),('after',header.read_bytes())]:
 (S/'tools/componentizer/native_set/forwarded_trusted_arguments.h').write_bytes(data)
 args=list(map(str,['clang++-18','-shared','-fPIC','-O2',S/'tools/componentizer/btf_type_pass.cpp','-o',B/(arm+'.so'),*flags,'-std=c++17','-I'+str(ROOT/'kernel/tools/lib'),'-l:libbpf.so.1']))
 result=subprocess.run(args,capture_output=True);(R/('build-'+arm+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr));result.check_returncode()
