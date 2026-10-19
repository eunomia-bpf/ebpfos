"""Fresh original-source mmap qualification before a packaged SQLite trial."""
from pathlib import Path
import gzip,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked
STATE=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json'

def main():
 assert not STATE.exists(),'preserve actual attempts; never restart in an earlier run'
 stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());name='wk-sqlite-cli-'+stamp
 work=ROOT/'.build/wk-whole-kernel'/name;raw=ROOT/'results'/name
 work.mkdir();raw.mkdir();state=dict(build=str(work),raw=str(raw),phase='fresh original source intake;no application claim')
 STATE.write_text(json.dumps(state))
 prior=json.loads(gzip.decompress((ROOT/'results/rt-groups-bulk-20261019-01/source-start.json.gz').read_bytes()))
 argv=prior['argv'];base=ROOT/'.build/rt-distinct-components-image-20261018-01'
 manifest=[dict(id=1,function='__x64_sys_mmap',module='arch/x86',source=str(base/'source/arch/x86/kernel/sys_x86_64.c'),source_build='/var/tmp/sc-native-inline-cr4-20261012/image',source_command='arch/x86/kernel/.sys_x86_64.o.cmd')]
 (work/'manifest.json').write_text(json.dumps(manifest))
 for option,value in [('--manifest',work/'manifest.json'),('--work',work/'original'),('--out',raw/'original')]:argv[argv.index(option)+1]=str(value)
 state['argv']=argv;state['compiler']=prior['compiler'];STATE.write_text(json.dumps(state))
 table(HERE,'progress',[dict(stage=state['phase'],KVM_calls=0,new_linked_names=0)])
 (HERE/'analysis.md').write_text('# Packaged SQLite mmap deployment: source qualification\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Fresh qualification of the unmodified configured `__x64_sys_mmap` source using the shared source compiler and real complete-object KVM checks. No application result is claimed. Historical e927 SQLite inputs have retired;this is a separate image/cohort,not a causal rerun of that study. The retained ed435a749 image SHA fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13 is borrowed in place:4CPUs/4096MiB,unchanged1M instruction budget,inherited2048-subprogram cap versus upstream256. Tools reuse RT frozen0d3c5f9ab +NULL64391e131 and60dbe85f4 source/import localization. Original source andnative boundary semantics remain;no placeholder bodies orbudget change. [Progress](progress.csv).\n\nIf the current source qualifies,the next experiment offers the existing bounded MAP_POPULATE policy to an unchanged packaged SQLite CLI,with native andunchanged-body references,scan/indexed negative control,actual cost-aware keep/rollback andseparately reported full application,ordinary-call andselection costs. No new workload/horizon is inferred from the earlier timing;the complete plan must be frozen before new pricing. This does not add a new source target ornew linked name.\n')
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK starts fresh original mmap source qualification onthe retained fdc2 image before packaged SQLite deployment;retired historical inputs are not reused orclaimed comparable. Actual application pricing pending;no new source target/name orbudget change.')
 begin=time.monotonic_ns();p=subprocess.run(argv,capture_output=True)
 (raw/'original-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin,compiler=prior['compiler'])).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 state.update(phase='source command returned;readback pending',rc=p.returncode);STATE.write_text(json.dumps(state))
 print(json.dumps(state),flush=True)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-3000:])

if __name__=='__main__':main()
