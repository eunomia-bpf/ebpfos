#!/usr/bin/env python3
"""Replay the retained scheduler type refusals; perform no activation."""
from pathlib import Path
import argparse,csv,gzip,io,json,subprocess,hashlib
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file());RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
 source=ROOT/'results/rt-scheduler-switch-20261015-05/entry-kvm-01-compiled/compiled';rows=list(csv.DictReader(io.StringIO(gzip.decompress((source/'journal.csv.gz').read_bytes()).decode())));refused=[r for r in rows if r['step'].startswith('prepare-only-') and r['result']=='-91'];assert len(refused)==24
 (w/'selection.txt').write_text(''.join(r['step'][len('prepare-only-'):]+'\n' for r in refused))
 inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];lib=RT/'kernel-source/tools/lib/bpf/libbpf.a'
 for name in ['layout','controls']:command(name+'-build',['clang++-18','-O2','-std=c++17',*inc,HERE/(name+'.cpp'),lib,'-lelf','-lz','-lzstd','-o',w/name])
 findings=command('findings',[w/'layout',RT/'switch-image-03/vmlinux',RT/'entry-component/component.o',w/'selection.txt']);controls=command('controls',[w/'controls'])
 assert findings==(HERE / 'findings.csv').read_bytes();assert controls==(HERE / 'controls.csv').read_bytes()
 (out/'replay.json.gz').write_bytes(gzip.compress(json.dumps(dict(actual_retained_refusals=24,findings_byte_identical=True,controls_byte_identical=True,new_KVM_runs=0,new_entries=0)).encode()));print('24 retained refusals replayed; 23 matching layouts with strict prototype case; seven controls pass')
if __name__=='__main__':main()
