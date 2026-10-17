#!/usr/bin/env python3
"""Price the check around an actual atomic access to the same Linux word."""
import argparse,csv,gzip,importlib.util,json,os,shlex,subprocess,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';identity=json.load(gzip.open(out/'identity.json.gz'));image=Path(identity['image']);base=Path(identity['baseline']);sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07';env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'));frozen=w/'sources'/identity['compiler']
def command(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=env);(out/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode()
inc=['-I'+str(frozen),'-I'+str(sdk/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','bitwriter','transformutils'],text=True))
command('cost-source',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-ffreestanding','-emit-llvm','-c',HERE/'cost.c','-o',w/'cost-unbound.bc'])
with zipfile.ZipFile(base/'module-sources.zip') as z:(w/'dirty-original.bc').write_bytes(gzip.decompress(z.read('units/4302.bc.gz')))
command('cost-bind-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'cost-bindings.cpp','-o',w/'cost-bindings'])
command('cost-bind',[w/'cost-bindings',w/'cost-unbound.bc',w/'dirty-original.bc',w/'cost-before.bc'])
command('cost-check',['opt-18','-load-pass-plugin='+str(w/'checks.so'),'-passes=proto-atomic-word-check,verify',w/'cost-before.bc','-o',w/'cost-all.bc'])
command('cost-join-build',['clang++-18','-O2',*flags,'-std=c++17',HERE / '../sched-explicit-checks/cost-shape.cpp','-o',w/'cost-join'])
command('cost-join',[w/'cost-join',w/'cost-before.bc',w/'cost-all.bc',w/'cost.bc']);command('cost-verify',['opt-18','-passes=verify',w/'cost.bc','-disable-output']);command('cost-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',w/'cost.bc','-o',w/'cost.o'])
objects=[]
for name in ['field_authority','field_authority_load']:
 target=w/(name+'.o');command('cost-'+name,['clang-18','-O2','-std=c11',*inc,'-c',frozen/'tools/componentizer/idioms'/(name+'.c'),'-o',target]);objects.append(target)
command('cost-control-build',['clang++-18','-static','-O2',*inc,HERE/'cost-control.cpp',*objects,sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'cost-control'])
source_rows=[r for r in csv.DictReader(gzip.open(base/'field-authority.tsv.gz','rt'),delimiter='\t') if r['function']=='dirty_sched_domain_sysctl'];assert len(source_rows)==1 and source_rows[0]['offset']=='0' and source_rows[0]['size']=='8'
# Both fixture functions perform exactly this original eight-byte scalar write.
(w/'cost-fields.tsv').write_text('function\tbtf_id\toffset\tsize\n'+''.join(n+'\t'+source_rows[0]['btf_id']+'\t0\t8\n' for n in ['word_before','word_after']))
spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
transport.guest(w/'cost-guest',out/'cost',image/'arch/x86/boot/bzImage',{'control':w/'cost-control','cost.o':w/'cost.o','fields.tsv':w/'cost-fields.tsv'},'echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control > /output/control.log 2>&1\necho $? > /output/control.rc\n','cost')
assert gzip.decompress((out/'cost/cost/control.rc.gz').read_bytes()).strip()==b'0','cost refused; raw retained'
print('atomic-word cost complete')
