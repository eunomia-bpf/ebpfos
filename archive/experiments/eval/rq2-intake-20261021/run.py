#!/usr/bin/env python3
"""Freeze inherited RQ2 extracts and rejoin protocol-specific prices without new KVM."""
import argparse,gzip,json,subprocess,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def replay_primary(out):
 destination=ROOT/'.build/wk-whole-kernel'/('rq2-primary-'+out.name)
 result=subprocess.run([sys.executable,HERE.parent/'overhead/scale_report.py','--raw',ROOT/'results/u-overhead-scale-20261019/primary','--out',destination],cwd=ROOT,capture_output=True);(out/'primary-reader.log.gz').write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();rows=[]
 for path in sorted(destination.glob('*.csv')):
  expected=HERE.parent/'overhead/scale-primary'/path.name;rows.append(dict(file=path.name,bytes=path.stat().st_size,byte_identical=path.read_bytes()==expected.read_bytes()))
 assert len(rows)==15 and all(r['byte_identical']for r in rows)
 with tarfile.open(out/'primary-readback.tar.gz','w:gz')as archive:
  for path in sorted(destination.glob('*.csv')):archive.add(path,arcname=path.name)
 (out/'primary-raw-readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(tables=rows,source='results/u-overhead-scale-20261019/primary',work_path=str(destination.relative_to(ROOT)),new_KVM_boots=0)).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();overhead=HERE.parent/'overhead'
 files=[overhead/name for name in ['scale-current-coverage.csv','scale-current-coverage-summary.csv','scale-scope-summary.csv','scale-current-stops.csv']]+[HERE.parent/'witnessed-compiler-refresh-20261021/results.csv']
 import csv
 with files[0].open()as stream:columns=csv.DictReader(stream).fieldnames
 labels=[c.removesuffix('_classes')for c in columns if c.endswith('_classes')and c!='suspended_matched_classes']
 for label in labels:
  folder=overhead/('scale-'+('serio'if label=='narrow_results'else label.replace('_','-')));files.extend([folder/'scale-functions.csv',folder/'scale-workload-ratios.csv'])
 paths=[]
 for source in files:
  relative=source.relative_to(ROOT);target=out/'extracts'/str(relative);target.parent.mkdir(parents=True,exist_ok=True);Path(str(target)+'.gz').write_bytes(gzip.compress(source.read_bytes()));paths.append(str(relative))
 compiler_report=ROOT/'archive/experiments/p-asm-files/saved-read-cursors-20261021/comparison.csv'
 scope={r['function']:r for r in csv.DictReader((overhead/'scale-current-coverage.csv').open())};changes=[r for r in csv.DictReader(compiler_report.open())if r['name']in scope]
 (out/'compiler-delta-intake.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(compiler_report.relative_to(ROOT)),rows=changes,unpriced_names=sorted({r['name']for r in changes if scope[r['name']]['input_matched']=='0'}),scope='published compiler cursor comparison; no changed verdict for an unpriced witness, so no new timing attempt')).encode()))
 (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(paths=paths,scope='already published CSV extracts; current traced body-class coverage and controlled WK fixtures kept separate; no raw timing replay or new KVM')).encode()))
 replay_primary(out)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(argv,cwd=ROOT,check=True)
if __name__=='__main__':main()
