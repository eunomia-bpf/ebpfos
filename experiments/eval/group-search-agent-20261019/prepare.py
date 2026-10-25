"""Prepare one original and one explicit sorted-group search proposal."""
from pathlib import Path
import gzip
import hashlib
import json
import shlex
import subprocess
import sys
import time
import datetime
import math

ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/group-search-agent-current.json'
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table
from runtime.measure.measurement_build import build_measurement,build_count_observer
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from entry_build import build
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import submit


def main():
    resume=sys.argv[1:]==['--resume-observer']
    begin=time.monotonic_ns()
    if resume:
        state=json.loads(STATE.read_text());assert state['rc']==1 and 'bpf_helper_defs.h' in state['error']
        work=Path(state['build']);raw=Path(state['raw'])
        # The first attempt omitted a whole-preparation timer in its failure
        # receipt. Charge an explicit upper bound from its second-rounded
        # start stamp through the retained failure mtime, not a measured time.
        started=datetime.datetime.strptime(work.name.removeprefix('wk-group-search-agent-'),'%Y%m%dT%H%M%SZ').replace(tzinfo=datetime.timezone.utc).timestamp()
        prior_charge=math.ceil((raw/'preparation-failure.json.gz').stat().st_mtime-started)*10**9
        table(HERE,'setup-refusals',[dict(stage='generated observer header missing',KVM_boots=0,
            charged_ns=prior_charge,clock='UTC filesystem upper bound, rounded up',
            scope='conservative charge for first complete preparation; not an instrumented elapsed timer')])
    else:
        assert not STATE.exists(), 'retain the first actual attempt'
        prior_charge=0;stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
        work=ROOT/'.build/wk-whole-kernel'/('wk-group-search-agent-'+stamp)
        raw=ROOT/'results'/work.name;work.mkdir();raw.mkdir()
        state=dict(build=str(work),raw=str(raw),phase='source preparation; no KVM yet',actual_KVM_boots=0)
        STATE.write_text(json.dumps(state))
    proposal=dict(function='groups_search',already_linked=True,scope='global internal helper; not private per-process selection',
        change='probe the first element after the original NULL/count reads; return one on a hit; retain original binary-search fallback',
        source_contract='native group_info vectors are sorted before publication; the original binary search already requires this invariant',
        application='unmodified GNU tar and setpriv; 4096 eight-byte files at depth16, fsuid/fsgid1000,4097 supplementary groups',
        controls='first-group files, last-group files, nonmember denial and unchanged compiled version; native-only shams',
        rounds=4,samples=8,minimum_gain=.05,qualifying_wins=24,future_jobs=512,
        primary_copies=3,clock='CLOCK_MONOTONIC_RAW',new_linked_names=0,
        source_equivalence='not proved; bounded differential workloads and unchanged verifier checks')
    (HERE/'proposal.json').write_text(json.dumps(proposal,indent=2)+'\n')
    initial_analysis=('# Agent proposal on group membership and GNU tar\n\n'
        f'Raw: `{raw.relative_to(ROOT)}/`. Preparation in progress; no new admission, entry, timing or keep result is claimed. '
        'The already-linked hook-free `groups_search` helper is the new original target, within the accounting family. '
        'The explicit proposal adds a first-element hit check and retains the original search, checked reads, NULL handling and iterator cleanup. '
        'It relies on the same sorted-group invariant as the original binary search; no sortedness, ownership or lifetime fact is granted to the verifier. '
        'Native Linux constructs the credentials through unmodified setpriv. Unmodified GNU tar archives a provided deep-path fixture as uid/gid1000; '
        'hot files use supplementary group0, control files use group4096, and group5000 must remain inaccessible. '
        'Complete archive byte counts and hashes must match native. This is a configured application workload, not a production deployment or a mutable-credential proof.\n\n'
        'The fixed [proposal](proposal.json) retains 32 matched samples, 5% gain,24 qualifying wins and payback within512 actual future jobs per copy. '
        'Three independent prices are bracketed by two native-only shams; one short counted preflight has no keep/price credit. '
        'Application wall, ordinary access-syscall loops and selection API wall use CLOCK_MONOTONIC_RAW in separate scopes. '
        'No isolated binding price or whole-machine pause is claimed. Current host preparation and counted guest work are charged; '
        'historical source/kernel/runtime construction and untimed work remain unamortized. '
        'The common named runtime owns loading, linking, retained versions, switching and the keep/rollback decision. '
        'The borrowed aa8331 L1 image uses4 CPUs/4GiB,unchanged1M instruction budget and inherited2048 subprogram cap versus upstream256. '
        'Canonical IR/BTF/images stay in place, no new KOperation/verifier change/full-image epoch. '
        'The sole full-image batch continues. No sched_ext hook exists for this helper.\n')
    if not resume:(HERE/'analysis.md').write_text(initial_analysis)
    table(HERE,'progress',[dict(phase='preparing',KVM_boots=0,new_linked_names=0,application_benefit='unmeasured')])
    submit(ROOT,[HERE/'proposal.json',HERE/'analysis.md',HERE/'progress.csv',HERE/'group_flow.c',Path(__file__),
                 ROOT/'tools/componentizer/idioms/search_first_key.cpp'],note='WK freezes new already-linked groups_search agent target/GNUtar workload; first-element proposal retains original fallback,512-job horizon/32samples/5%24wins fixed before timing;0KVM/results yet.')
    commands=[]
    def command(label,args):
        args=list(map(str,args));start=time.monotonic_ns();p=subprocess.run(args,cwd=ROOT,capture_output=True)
        record=dict(label=label,argv=args,rc=p.returncode,elapsed_ns=time.monotonic_ns()-start,clock='CLOCK_MONOTONIC')
        commands.append(record);(raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
        table(HERE,'preparation-commands',[dict(stage=r['label'],rc=r['rc'],elapsed_ns=r['elapsed_ns'],clock=r['clock']) for r in commands])
        if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1800:])
        return p
    image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
    if resume:
        manifests=[json.loads((work/f'entry-{v}/functions.json').read_text())[0]for v in range(2)]
        measurement=work/'measurement/function-measure'
    else:
        manifests,measurement=prepare_bodies(work,raw,command)
    sdk=ROOT/'.build/u-rq4-20261019/source';compiler=ROOT/'.build/u-overhead-task-20261019/compiler'
    libbpf=Path('/workspaces/canonical/u-entry-spans-20261019/libbpf.a')
    start=time.monotonic_ns()
    if not resume:
        build(work/'catalog-v0.json',sdk,libbpf,compiler/'field_authority.o',compiler/'field_authority_load.o',
              work/'controller',raw/'controller-build',independent=True)
    observer=build_count_observer(work/('observer-repaired'if resume else'observer'),raw/('observer-build-repaired'if resume else'observer-build'),sdk,
        generated_headers=ROOT/'.build/u-overhead-task-20261019/primary/sdk-headers')
    table(HERE,'controller-build',[dict(elapsed_ns=time.monotonic_ns()-start,clock='CLOCK_MONOTONIC',reused_controller=int(resume))])
    finish(work,raw,state,manifests,measurement,observer,prior_charge+time.monotonic_ns()-begin)


def prepare_bodies(work,raw,command):
    image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
    original=work/'original';candidate=work/'proposal';original.mkdir();candidate.mkdir()
    unit=ROOT/'results/wk-open-image-20261019T033119Z/units/4117.bc.gz'
    (original/'4117.bc').write_bytes(gzip.decompress(unit.read_bytes()))
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
    command('proposal-tool',['clang++-18','-O2',ROOT/'tools/componentizer/idioms/search_first_key.cpp',*flags,'-o',work/'search-first-key'])
    command('proposal',[work/'search-first-key',original/'4117.bc','groups_search',candidate/'4117.bc'])
    source=ROOT/'results/u-overhead-witnesses-20261019'
    template=json.loads(gzip.decompress((source/'prepare-command.json.gz').read_bytes()))
    manifests=[]
    for v,units in enumerate([original,candidate]):
        manifest=[dict(id=4117,function='groups_search',module='kernel',status='retained',
            ir_sha256=hashlib.sha256((units/'4117.bc').read_bytes()).hexdigest(),source_btf=str(image/'vmlinux'))]
        path=work/f'manifest-{v}.json.gz';path.write_bytes(gzip.compress(json.dumps(manifest).encode(),mtime=0))
        args=list(template)
        for flag,value in [('--manifest',path),('--units',units),('--work',work/f'entry-{v}'),('--out',raw/f'entry-{v}')]:args[args.index(flag)+1]=str(value)
        command(f'prepare-{v}',args)
        rows=json.loads((work/f'entry-{v}/functions.json').read_text())
        if len(rows)!=1 or rows[0]['status']!='emitted':raise RuntimeError('entry refusal: '+json.dumps(rows))
        manifests.append(rows[0]);catalog=[dict(rows[0],object=f'/v{v}.o',fields=f'/v{v}.tsv')]
        (work/f'catalog-v{v}.json').write_text(json.dumps(catalog))
    (raw/'prepared-versions.json.gz').write_bytes(gzip.compress(json.dumps(manifests).encode(),mtime=0))
    command('application-build',['clang-18','-O2','-static','-Wall','-Wextra','-Werror',HERE/'group_flow.c','-o',work/'group-flow'])
    start=time.monotonic_ns();measurement=build_measurement(work/'measurement',raw/'measurement-build')
    table(HERE,'shared-client-build',[dict(elapsed_ns=time.monotonic_ns()-start,clock='CLOCK_MONOTONIC')])
    return manifests,measurement


def finish(work,raw,state,manifests,measurement,observer,preparation):
    image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
    files={'function-measure':work/'group-flow','function-measure-real':measurement,'group-flow':work/'group-flow',
        'function-link':work/'controller/controller','manager.o':work/'controller/function_entries.bpf.o',
        'observer.o':observer,'catalog-v0.json':work/'catalog-v0.json','catalog-v1.json':work/'catalog-v1.json',
        'setpriv':Path('/usr/bin/setpriv'),'tar':Path('/usr/bin/tar'),'ld.so':Path('/lib64/ld-linux-x86-64.so.2')}
    for v,row in enumerate(manifests):files[f'v{v}.o']=Path(row['object']);files[f'v{v}.tsv']=Path(row['fields'])
    for name in ['libcap-ng.so.0','libacl.so.1','libselinux.so.1','libpcre2-8.so.0','libc.so.6']:files[name]=Path('/lib/x86_64-linux-gnu')/name
    sample=work/'sample-plan.json';sample.write_text(json.dumps([dict(function='groups_search',slot=0,result_bits=32,scalar_differential=False)]));files[sample.name]=sample
    known=work/'known-cost.ns';known.write_text(str(preparation));files[known.name]=known
    plan=dict(scope='global',resident_versions=True,functions=['groups_search'],clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=8,warmups=1,reverse_rounds=True,
        phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],
        workloads=[dict(name='tar-hot',argv=['/group-flow','hot']),dict(name='tar-last',argv=['/group-flow','last']),dict(name='permission-cost',argv=['/group-flow','cost'])],
        evolution=dict(proposal='proposal',reference='original',workload='tar-hot',future_jobs=512,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
    pp=work/'plan.json';pp.write_text(json.dumps(plan));files[pp.name]=pp
    (HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    session=dict(image=str(image/'arch/x86/boot/bzImage'),files={n:str(p)for n,p in files.items()},controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',
        count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=4096,timeout_seconds=1800)
    (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
    table(HERE,'inputs',[dict(name=n,path=str(p),bytes=p.stat().st_size)for n,p in files.items()])
    table(HERE,'preparation',[dict(elapsed_ns=preparation,clock='CLOCK_MONOTONIC',source='current complete host preparation, incl command failures; historic construction/untimed work excluded',new_source_variants=1,new_linked_names=0)])
    state.pop('error',None)
    state.update(phase='prepared; actual counted preflight pending',preparation_ns=preparation,rc=0)
    STATE.write_text(json.dumps(state));(raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(state=state,plan=plan,session=session)).encode(),mtime=0))
    submit(ROOT,[p for p in HERE.iterdir()if p.is_file()],note='WK prepared original/first-element groups_search graphs through common source/entry tools; actual KVM pending, no benefit/admission claimed. FrozenGNUtar/setpriv cohort andall known host preparation retained.')
    print(json.dumps(state),flush=True)


if __name__=='__main__':
    try:main()
    except Exception as error:
        if STATE.exists():
            state=json.loads(STATE.read_text());state.update(phase='preparation stopped; actual diagnostic retained',error=repr(error),rc=1);STATE.write_text(json.dumps(state))
            raw=Path(state['raw']);(raw/'preparation-failure.json.gz').write_bytes(gzip.compress(json.dumps(state).encode(),mtime=0))
            with(HERE/'analysis.md').open('a')as f:f.write('\nActual preparation stop: `'+repr(error).replace('`','')+'`. No KVM or application result is credited.\n')
            submit(ROOT,[p for p in HERE.iterdir()if p.is_file()],note='WK retains actual groups_search proposal preparation stop; no KVM/application/keep result credited.')
        raise
