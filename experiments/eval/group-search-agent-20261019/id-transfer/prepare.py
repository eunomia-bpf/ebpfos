"""Transfer the existing witnessed accounting proposal to unmodified GNU id."""
from pathlib import Path
import gzip,importlib.util,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/accounting-gnu-id-current.json'


def main():
    assert not STATE.exists(),'retain first preparation'
    begin=time.monotonic_ns();parent=json.loads((ROOT/'.build/wk-whole-kernel/group-search-agent-current.json').read_text())
    assert parent['phase'].startswith('complete: zero compiled')
    # One accounting experiment build tree shares the current client. The
    # zero-engagement target and this independent plan keep separate raw arms.
    work=Path(parent['build'])/'id-transfer';raw=Path(parent['raw'])/'id-transfer';work.mkdir();raw.mkdir()
    state=dict(build=str(work),raw=str(raw),phase='preparation; no GNU id KVM yet',actual_KVM_boots=0)
    STATE.write_text(json.dumps(state));base=ROOT/'.build/rt-distinct-components-image-20261018-01/groups-demo'
    (HERE/'analysis.md').write_text('# Existing accounting proposal in GNU id\n\n'
        f'Raw: `{raw.relative_to(ROOT)}/`, within the cited two-target accounting run. '
        'The zero-engagement groups_search target stops before pricing. The next target is the already-witnessed __x64_sys_getgroups; '
        'its existing eight-GID copy graph is offered to unmodified GNU coreutils id -G. This is a transfer,not a new source proposal or linked name. '
        'Every job must print the complete ordered4097-GID vector. Native Linux,unchanged compiled code andan unselected native sibling remain. '
        'The same common public runtime owns both real graph loads,per-process selection andthe keep/rollback decision. '
        'The fixed plan has32 matched samples,5% median gain,24 qualifying wins and1024 actual future jobs percopy. '
        'Three probe-free prices andtwo native-only shams follow a one-round/one-sample/eight-future counted preflight. '
        'All application,512-call ordinary loops andAPI walls use CLOCK_MONOTONIC in separate scopes. '
        'The earlier target exploration charge plus current preparation andcounted guest round are charged to every decision; '
        'historical source/kernel/runtime construction anduntimed work remain excluded/unamortized. '
        'This is not net experiment profit orproof that per-process selection isnecessary. '
        'Borrowed fdc2 L1,4CPU/4GiB,unchanged1M instruction budget andinherited2048 subprogram cap versus upstream256. '
        'No sched_ext hook exists for this entry; no new kernel build,placeholder body orcanonical input copy.\n')
    table(HERE,'progress',[dict(stage='preparation',actual_KVM_boots=0,new_linked_names=0)])
    submit(ROOT,[HERE/'analysis.md',HERE/'progress.csv',Path(__file__),HERE/'groups_init.c'],note='WK moves from zero-engagement helper to already-witnessed accounting entry/GNUid; fixed32pairs/5%24wins/1024future before timing;0newsourcevariants/names. Same accounting build tree/shared client.')
    files={}
    for v,source in enumerate([base/'original/entry/functions.json',base/'bulk/source-private-tail/entry/functions.json']):
        rr=json.loads(source.read_text());assert len(rr)==1 and rr[0]['status']=='emitted'
        for key,suffix in [('object','.o'),('fields','.tsv')]:files[f'v{v}{suffix}']=rr[0][key];rr[0][key]=f'/v{v}{suffix}'
        catalog=work/f'catalog-v{v}.json';catalog.write_text(json.dumps(rr));files[catalog.name]=str(catalog)
    path=ROOT/'experiments/eval/accounting-python-agent-20261019/repair_controller.py'
    spec=importlib.util.spec_from_file_location('retained_accounting_controller',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    controller=module.rebuild_controller(work,raw)
    commands=[['clang-18','-static','-O2',str(HERE/'groups_init.c'),'-o',str(work/'groups-init')],
              ['clang-18','-static','-O2','-Wall','-Wextra','-Werror',str(ROOT/'experiments/eval/accounting-bulk-agent-20261019/getgroups_cost.c'),'-o',str(work/'getgroups-cost')]]
    for i,args in enumerate(commands):
        p=subprocess.run(args,capture_output=True);(raw/f'build-{i}.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
    files.update({'function-measure':str(work/'groups-init'),'function-measure-real':str(Path(parent['build'])/'measurement/function-measure'),
        'getgroups-cost':str(work/'getgroups-cost'),'function-link':str(controller/'controller'),'manager.o':str(controller/'function_entries.bpf.o'),
        'task-manager.o':str(controller/'task_views.bpf.o'),'observer.o':str(base/'observer.o'),'id':'/usr/bin/id','ld.so':'/lib64/ld-linux-x86-64.so.2'})
    for name in ['libselinux.so.1','libpcre2-8.so.0','libc.so.6']:files[name]=str(Path('/lib/x86_64-linux-gnu')/name)
    sample=work/'sample-plan.json';sample.write_text(json.dumps([dict(function='__x64_sys_getgroups',slot=0,result_bits=64,scalar_differential=False)]));files[sample.name]=str(sample)
    import csv
    earlier=int(next(csv.DictReader((HERE.parent/'charged-preparation.csv').open()))['charged_known_ns'])
    preparation=earlier+time.monotonic_ns()-begin;known=work/'known-cost.ns';known.write_text(str(preparation));files[known.name]=str(known)
    app=['/ld.so','--library-path','/','/id','-G']
    plan=dict(scope='task',resident_versions=True,native_peer=True,job_counts=True,functions=['__x64_sys_getgroups'],clock='CLOCK_MONOTONIC',rounds=4,samples=8,warmups=1,reverse_rounds=True,
        phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],
        workloads=[dict(name='gnu-id',argv=app),dict(name='ordinary-getgroups',argv=['/getgroups-cost','@OUTPUT@'])],
        evolution=dict(proposal='proposal',reference='original',workload='gnu-id',future_jobs=1024,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
    pp=work/'plan.json';pp.write_text(json.dumps(plan));files[pp.name]=str(pp);(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    session=dict(image=str(base.parent/'image-imports71/arch/x86/boot/bzImage'),files=files,controller='function-link',manager='manager.o',task_manager='task-manager.o',
        catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=4096,timeout_seconds=900)
    (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n');table(HERE,'inputs',[dict(name=n,path=p,bytes=Path(p).stat().st_size)for n,p in files.items()])
    table(HERE,'preparation',[dict(earlier_target_charge_ns=earlier,current_host_preparation_ns=preparation-earlier,charged_preparation_ns=preparation,clock='current MONOTONIC; inherited explicitly labeled first-target charge',new_source_variants=0,new_linked_names=0)])
    state.update(phase='prepared; actual counted GNUid preflight pending',preparation_ns=preparation,rc=0);STATE.write_text(json.dumps(state))
    (raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(state=state,plan=plan,session=session)).encode(),mtime=0))
    submit(ROOT,[p for p in HERE.iterdir()if p.is_file()],note='WK GNUid accounting transfer prepared; current matching retained controller plus shared client; first-target exploration charge carried forward. No KVM/benefit/newname claimed yet.')
    print(json.dumps(state),flush=True)


if __name__=='__main__':main()
