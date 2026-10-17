#!/usr/bin/env python3
"""Check preserved source operands and record emitted code, without execution."""
import argparse,csv,gzip,hashlib,json,os,shlex,subprocess,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));base=Path(identity['baseline']);work=raw/'work/controls';work.mkdir(exist_ok=True)
env=dict(os.environ,EBPFOS_TYPE_BTF=identity['frozen']['kernel_build']+'/vmlinux',PX2_PERCPU_CHECK_MODE='payload')
def run(label,argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True,env=env)
 (raw/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,argv)),rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','bitwriter'],text=True))
frozen=raw/'work/sources'/identity['frozen']['git']
run('audit-build',['clang++-18',*flags,'-O2','-std=c++17','-I'+str(frozen),HERE/'audit.cpp','-o',work/'audit'])
with zipfile.ZipFile(base/'module-sources.zip') as z:(work/'before.bc').write_bytes(gzip.decompress(z.read('units/4110.bc.gz')))
for mode in ['range','select','payload']:(work/(mode+'.bc')).write_bytes(gzip.decompress((raw/mode/'units/4110.bc.gz').read_bytes()))
controls=json.loads(run('audit',[work/'audit',work/'before.bc',work/'range.bc',work/'select.bc',work/'payload.bc','account_system_index_time']))
for mode in ['range','select','payload']:
 env['PX2_PERCPU_CHECK_MODE']=mode
 final=json.loads(run('final-source-replay-'+mode,['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-percpu-array-check,verify',work/'before.bc','-o',work/'final.bc']))
 assert final['checks']==1
 assert (work/'final.bc').read_bytes()==(work/(mode+'.bc')).read_bytes()
 controls.append(dict(form='final source replay '+mode,byte_identical_to_loaded_unit=True,implementation_sha256=hashlib.sha256((HERE/'check.cpp').read_bytes()).hexdigest()))
repeat=json.loads(run('repeat',['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-percpu-array-check,verify',work/'final.bc','-o',work/'repeat.bc']))
assert repeat['checks']==0;controls.append(dict(form='repeat payload pass',extra_checks=0))
for form in ['private-root','wide-index','tied-output']:
 run('make-'+form,[work/'audit','--'+form,work/'before.bc',work/(form+'.bc'),'fixture'])
 negative=json.loads(run(form,['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-percpu-array-check,verify',work/(form+'.bc'),'-o',work/(form+'-after.bc')]))
 assert negative['checks']==0;controls.append(dict(form=form,extra_checks=0))
for mode in ['control','range','select','payload']:
 obj=work/(mode+'.o');obj.write_bytes(gzip.decompress((raw/mode/'load-objects/4110.o.gz').read_bytes()))
 run(mode+'-bpf-code',['llvm-objdump-18','-dr','--no-show-raw-insn',obj])
 run(mode+'-symbols',['llvm-readelf-18','--symbols','--wide',obj])
(raw/'host-controls.json.gz').write_bytes(gzip.compress(json.dumps(controls).encode()))
print(json.dumps(controls))
