"""Replay actual receipts without compiler/KVM calls; archive owned derived inputs."""
from pathlib import Path
import csv,gzip,hashlib,json,os,shutil,stat,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text());raw=Path(state['raw']);build=Path(state['build']);checks=[]
 workspace=build/'reader-workspace';(workspace/'runtime').mkdir(parents=True,exist_ok=True);(workspace/'runtime/__init__.py').write_text('')
 functional=workspace/'experiments/eval/framework-evolution/report.py';functional.parent.mkdir(parents=True,exist_ok=True)
 for name in ['', 'round2']:
  source=raw/name;out=HERE/name;target=build/('readback-'+(name or'round1'));target.mkdir(exist_ok=True)
  functional.write_bytes(gzip.decompress((source/'functional-reader-source.py.gz').read_bytes()));(workspace/'runtime/measure/measurement.py').write_bytes(gzip.decompress((source/'common-reader-source.py.gz').read_bytes()))
  code='import sys,importlib.util;from pathlib import Path;sys.path.insert(0,sys.argv[1]);s=importlib.util.spec_from_file_location("archived_reader",sys.argv[2]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.report(Path(sys.argv[3]),Path(sys.argv[4]))'
  p=subprocess.run([sys.executable,'-c',code,str(workspace),str(functional),str(source),str(target)],capture_output=True)
  (source/'independent-readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=p.returncode,compiler_calls=0,KVM_calls=0)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));assert p.returncode==0,p.stderr.decode()
  for path in sorted(target.glob('*.csv')):
   assert path.read_bytes()==(out/path.name).read_bytes(),path
   checks.append(dict(round=name or'round1',table=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),match='byte identical',compiler_calls=0,KVM_calls=0))
  shutil.rmtree(target)
 shutil.rmtree(workspace);table(HERE,'independent-readback',checks)
 cumulative=[]
 for name in ['', 'round2']:
  out=HERE/name;d=next(r for r in table_rows(out,'measurement-decisions')if r['arm']=='priced');future=next(r for r in table_rows(out,'future-execution')if r['arm']=='priced')
  costs=table_rows(out,'measurement-command-costs');offer=next(r for r in costs if r['arm']=='priced'and r['kind']=='verify_materialize_link');restore=next(r for r in costs if r['arm']=='priced'and r['kind']=='restore_or_native_noop')
  cumulative.append(dict(round=name or'round1',policy_map_limit=64 if name else 128,application_gain=float(d['median_gain']),wins=d['wins'],samples=d['samples'],future_jobs=d['future_jobs'],projected_credit_ns=d['projected_credit_ns'],charged_preparation_ns=d['known_cost_ns'],guest_qualification_ns=d['predecision_guest_ns'],charged_total_ns=d['charged_cost_ns'],kept=d['keep'],actual_future_compiled_jobs=future['linked'],offer_verify_link_API_median_ns=offer['median_ns'],restore_or_noop_API_median_ns=restore['median_ns'],ordinary_function_call_cost='unmeasured',isolated_switch_pause='unmeasured',scope='global;CLOCK_MONOTONIC_RAW;complete jobs vs native and unchanged;API walls are cold control costs'))
 table(HERE,'agent-loop',cumulative)
 # Every member is owned derived data or a symlink record; borrowed images,
 # BTF and canonical whole-image IR are never dereferenced into this archive.
 archive=raw/'derived-inputs.zip';regular=[];links=[]
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
  for path in sorted(build.rglob('*')):
   mode=path.lstat().st_mode;name=str(path.relative_to(build))
   if stat.S_ISREG(mode):z.write(path,name);regular.append(path)
   elif stat.S_ISLNK(mode):
    info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(info,os.readlink(path));links.append(path)
  for p in sorted(set([*HERE.glob('*.py'),*HERE.glob('*.c'),ROOT/'experiments/eval/usefulness/budget_merge.cpp',ROOT/'experiments/eval/usefulness/single_user_policy.c',ROOT/'experiments/eval/usefulness/native_types.cpp',ROOT/'experiments/eval/crypto-agent-loop/client.c',ROOT/'experiments/rt-live/ondemand_prepare.py'])):
   z.write(p,'source/'+str(p.relative_to(ROOT)))
 with zipfile.ZipFile(archive)as z:
  assert z.testzip()is None
  for p in regular:assert z.read(str(p.relative_to(build)))==p.read_bytes()
  for p in links:assert z.read(str(p.relative_to(build))).decode()==os.readlink(p)
 table(HERE,'archives',[dict(path=str(archive.relative_to(ROOT)),bytes=archive.stat().st_size,regular_members=len(regular),symlinks_recorded=len(links),actual_build_byte_readbacks=len(regular),CRC='pass',canonical_copies=0)])
 snapshot=ROOT/'.build/wk-whole-kernel/cache-gc-latest.json.gz';receipt=json.loads(gzip.decompress(snapshot.read_bytes()));(raw/'cache-gc-snapshot.json.gz').write_bytes(snapshot.read_bytes());table(HERE,'disk',[dict(metric=k,value=v)for k,v in receipt.items()if isinstance(v,(int,float,bool))]);assert receipt['bounded']and receipt['after_allocated_bytes']<=receipt['max_bytes']
 print(json.dumps(dict(tables_replayed=len(checks),archive_bytes=archive.stat().st_size,rounds=cumulative)),flush=True)
if __name__=='__main__':main()
