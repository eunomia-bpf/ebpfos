#!/usr/bin/env python3
"""Freeze current compiler tools for evaluation without running an image census."""
import argparse,gzip,hashlib,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=8);a=p.parse_args();out=a.out.resolve();out.mkdir();build=ROOT/'.build/wk-whole-kernel'/('eval-tools-'+hashlib.sha256(str(out).encode()).hexdigest()[:12]);build.mkdir();started=time.monotonic()
 sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));spec=importlib.util.spec_from_file_location('wk_compiler_build',ROOT/'tools/eval/whole_image/run.py');batch=importlib.util.module_from_spec(spec);spec.loader.exec_module(batch)
 def packed(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(value))
 before=batch.source_key();git=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();packed(out/'executed-snapshot-compiler.py.gz',Path(__file__).read_bytes());packed(out/'source-status.txt.gz',subprocess.check_output(['git','status','--short'],cwd=ROOT))
 batch.build_all(build,out,a.jobs)
 compiler={f.name:batch.digest(f)for f in build.iterdir()if f.is_file()}
 for name in compiler:packed(out/'compiler'/(name+'.gz'),(build/name).read_bytes())
 identity=dict(scope='compiler tools only; no canonical image compilation or KVM result',source_key=before,source_key_after=batch.source_key(),git=git,compiler=compiler,lowering_stages=batch.stages(build,None,None),bpf_cpu='v3',kernel_build=None,native_set=None,seconds=time.monotonic()-started,libbpf=batch.digest(batch.libbpf_archive()),llvm=subprocess.check_output(['llc-18','--version'],text=True))
 packed(out/'identity.json.gz',json.dumps(identity).encode());print(json.dumps(dict(out=str(out),build=str(build),source_key=before,seconds=identity['seconds'])),flush=True)
if __name__=='__main__':main()
