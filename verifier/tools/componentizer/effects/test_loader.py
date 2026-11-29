"""Small-package controls for the standalone binding-state report. No build/KVM."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from verifier.tools.componentizer.effects.loader import evaluate, load_package
from verifier.tools.componentizer.effects.obligations import compare_obligations


def fixture():
    package = dict(id="candidate", scope="left", snapshot=12, dependencies_complete=True,
                   units=[dict(function="entry", requires=[dict(kind="entry", name="helper", provider="base"),
                                                         dict(kind="type", name="state:v1", provider="base")])],
                   entries=[dict(program="entry", entry="entry")], compared_versions=["old"],
                   writes_complete=True, writes=[], shared_types_complete=True, shared_types=[],
                   stored_address_sites_complete=True, stored_address_sites=[])
    providers = [dict(id=name, resident=True, runnable=True, scopes=["left"],
                      entries=["entry", "helper"], types=["state:v1"], depends_on=[])
                 for name in ("base", "new")]
    edit = dict(scope="left", entry="entry", before="base", after="new")
    state = dict(snapshot=12, commit_snapshot=12, coherent=True, providers=providers,
                 rules=[dict(id="rule", scope="left", entries=["entry", "helper"], providers=["base"], require_verified=False)],
                 bindings=[dict(scope="left", entry=name, provider="base", providers=["base"]) for name in ("entry", "helper")],
                 entries=[dict(scope="left", entry=name) for name in ("entry", "helper")],
                 co_running=[dict(id="old")], authority=[], contracts=[], shared_types=[],
                 publication=dict(mechanism="text-poke-epoch", quiescent=True, operation_boundary=True),
                 selection=dict(mechanism="kernel_rule/rule_tasks", outermost=True),
                 active=[dict(id="op", captured_decision="d1", decision="d1", providers=["base"])],
                 queued=[dict(id="work", captured_decision="d1", decision="d1", providers=["base"])],
                 callbacks=[], threads=[dict(id="thread", providers=["base"])],
                 decisions=[dict(id="d1", retained=True, providers=["base"])],
                 journals=[dict(id="inverse", version="candidate", old_version="old", snapshot=12,
                                saved_before_publication=True, pending=True, remaining=[], providers=["base", "new"],
                                patch=[edit], inverse=[dict(scope="left", entry="entry", before="new", after="base")])],
                 operation=dict(kind="publish", unlink_order=[]))
    state["complete"] = {key: True for key in ("providers", "rules", "bindings", "entries", "co_running", "authority",
                         "contracts", "shared_types", "active", "queued", "callbacks", "threads", "decisions", "journals")}
    graph = dict(complete=True, target="x86_64", data_layout="e", definitions={"$entry": {"blocks": []}})
    source = dict(obligations=compare_obligations(graph, graph, {}),
                  members=[dict(function="entry", comparisons=[dict(old=dict(version="old"))])])
    return package, state, source


def controls(out, *, reader=None, checker=None):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    package, state, source = fixture()
    baseline = evaluate(package, state, base=out, source=source)
    assert len(baseline["obligations"]) == 10
    assert all(v["status"] == "discharged" for v in baseline["obligations"].values()), baseline
    rows.append(dict(case="complete-small-package", result="pass", detail="10 conditional discharged rows"))

    from verifier.tools.componentizer.effects.loader import escaped_addresses
    site = dict(id='inode-work', version='candidate', callback='private_worker',
                storing_function='constructor', object_field='inode.work.func', providers=['new'])
    lease = dict(version='candidate', provider='new', kind='program_fd',
                 program_id=158, fdinfo_program_id=158, holder_pid=400, fd=7,
                 fd_open=True, holder_alive=True, acquired_before_retirement=True)
    p, s = deepcopy(package), deepcopy(state)
    p['stored_address_sites'] = [site]
    s['providers'][1]['program_id'] = 158
    s['held_program_refs'] = [lease]
    covered, gaps = escaped_addresses(p, s)
    assert covered[0]['status'] == 'discharged' and not gaps
    rows.append(dict(case='escaped-site-held-graph', result='pass', detail='actual program FD identity covers constructor graph'))
    pp,ss=deepcopy(p),deepcopy(s)
    ss['held_program_refs'][0].update(kind='program_pid_inventory')
    ss['held_program_refs'][0].pop('fd')
    ss['providers'][1]['observed']=dict(pids=[dict(pid=400)])
    assert escaped_addresses(pp,ss)[0][0]['status']=='discharged'
    ss['providers'][1]['observed']['pids']=[dict(pid=401)]
    assert escaped_addresses(pp,ss)[0][0]['status']=='open'
    rows.append(dict(case='escaped-current-program-owner',result='pass',
        detail='current kernel program/PID ownership covers a held graph without asserting a fresh FD number; stale or different owner stays open'))
    for name, mutate in [
        ('dead-holder', lambda p,s: s['held_program_refs'][0].update(holder_alive=False)),
        ('wrong-program', lambda p,s: s['held_program_refs'][0].update(fdinfo_program_id=159)),
        ('late-reference', lambda p,s: s['held_program_refs'][0].update(acquired_before_retirement=False)),
        ('wrong-version', lambda p,s: s['held_program_refs'][0].update(version='different')),
        ('incomplete-census', lambda p,s: p.update(stored_address_sites_complete=False)),
        ('unmapped-copy', lambda p,s: p['stored_address_sites'][0].update(unmapped_objects=['other.o'])),
        ('physical-retirement', lambda p,s: s['operation'].update(unlink_order=['new']))]:
        pp, ss = deepcopy(p), deepcopy(s)
        mutate(pp, ss)
        evidence, missing = escaped_addresses(pp, ss)
        assert missing, name
        if name == 'physical-retirement':
            assert evidence[0]['status'] == 'discharged', 'held references postpone rather than prove physical retirement'
        rows.append(dict(case='escaped-'+name, result='pass', detail='missing premise remains open'))
    from importlib import import_module
    holder = import_module('experiments.usecases.component-composition.high-frequency-20261123.controller')
    plan = holder.retained_version_plan([
        dict(id=1,name='constructor',pids=[dict(pid=10)],bytes_jited=100,bytes_memlock=4096),
        dict(id=1,name='constructor',pids=[dict(pid=10)],bytes_jited=100,bytes_memlock=4096),
        dict(id=2,name='other-version',pids=[dict(pid=11)],bytes_jited=500,bytes_memlock=4096)],10,'candidate')
    assert len(plan['programs']) == 1 and plan['bytes_jited'] == 100 and plan['bytes_memlock'] == 4096
    rows.append(dict(case='holder-version-id-and-memory', result='pass', detail='distinct program IDs counted once; other loader excluded'))
    # A stream controller needs only IDs and outcomes from its large receipt;
    # a fresh child decodes it, and every full evidence byte stays retained.
    import gzip
    from unittest.mock import patch
    receipt=out/'stream-receipt.json'
    full=dict(returncode=0,operations_tables=[dict(populated=True,map_id=23,target_id=9)],
        functions=[dict(scope_records={'large':'source detail '*1024},copies=[dict(load=dict(
            object='object.o',program='entry',program_id=42,load_error=0,execution_tier='trusted',
            diagnostic='full retained diagnostic'))])])
    original=json.dumps(full).encode();receipt.write_bytes(original)
    summary=holder.read_stream_receipt(receipt)
    assert summary['functions'][0]['copies'][0]['load']==dict(object='object.o',program='entry',
        program_id=42,load_error=0,execution_tier='trusted')
    assert summary['operations_tables']==full['operations_tables']
    shared=dict(full,entry_loads=[full['functions'][0]['copies'][0]['load']],
                functions=[dict(copies=[dict(load_ref=0)for _ in range(4096)])])
    receipt.write_text(json.dumps(shared));assert holder.read_stream_receipt(receipt)==summary
    assert holder.receipt_loads(shared)==[full['functions'][0]['copies'][0]['load']]
    rejected=deepcopy(shared)
    rejected['entry_loads'][0].update(load_error=-22,program_id=0,
        load_rejection='missing native callable\nretained full detail',
        rejection='ordinary rejection\nretained normal detail')
    receipt.write_text(json.dumps(rejected))
    failure=holder.read_stream_receipt(receipt)['functions'][0]['copies'][0]['load']
    assert failure['load_rejection']=='missing native callable'and failure['rejection']=='ordinary rejection'
    assert 'retained full detail'in receipt.read_text()
    receipt.write_bytes(original)
    kept=holder.retain_stream_evidence([receipt])
    assert gzip.decompress(Path(kept[0]['path']).read_bytes())==original
    assert kept[0]['original_bytes']==len(original) and not receipt.exists()
    # Losing final guest export must not discard already completed host
    # windows or turn unobserved load/application results into zero failures.
    failed=out/'failed-stream';failed.mkdir()
    events=[]
    for index,variant in enumerate(('image','stage-01','image')):
        for phase,stamp in (('begin',index),('end',index+1)):
            events.append(dict(phase='segment_'+phase,segment=index,variant=variant,
                host_monotonic=stamp,guest_monotonic_ns=stamp*10**9,guest_realtime_ns=stamp*10**9))
    (failed/'upgrade-markers.json').write_text(json.dumps(events))
    (failed/'host-contention.jsonl').write_text('')
    (failed/'host-error.json').write_text(json.dumps(dict(error='connection closed after fault')))
    (failed/'guest-serial.log.gz').write_bytes(gzip.compress(
        b'Oops: invalid opcode\nRIP: 0010:original_function+0x10/0x20\n'))
    for kind,side in (('http','selected'),('http','peer'),('redis','selected'),('redis-get','selected')):
        samples={str(index):[[index*10**9+1,index*10**9+1000001]]for index in range(3)}
        (failed/f'worker-{kind}-{side}-0.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            kind=kind,side=side,segment_samples=samples,errors=[dict(detail='connection closed')]
                if(kind,side)==('http','selected')else[])).encode()))
    plan=out/'failed-stream-plan.json';plan.write_text(json.dumps(dict(records=[dict(
        commit='retained-source',stage='stage-01',package='retained-package',entries=1)],segment_seconds=1)))
    report=out/'failed-stream-report'
    execution=subprocess.run([sys.executable,ROOT/'experiments/final-real-applications/upstream-live-20261128/live-report.py',
        '--source',failed,'--out',report,'--primary','postgres','--stream-plan',plan],capture_output=True,text=True)
    assert execution.returncode==0,execution.stderr
    observed=json.loads((report/'summary.json').read_text())
    assert observed['recovered_host_windows'] and observed['complete'] is False
    assert observed['any_entry_applied'] is None and observed['pg_transaction_rows'] is None
    assert 'fault location original_function+0x10/0x20'in observed['incomplete_run']['serial_fault_diagnostics']
    assert observed['per_step'][0]['bound_entries'] is None
    with (report/'stream-windows.csv').open()as stream:windows=list(csv.DictReader(stream))
    assert len(windows)==15
    assert all(r['requests']=='1'for r in windows if r['application']!='postgres')
    assert all(r['requests']==''for r in windows if r['application']=='postgres')
    # Completed per-step UART observations survive independently of the
    # final guest export. Joining a later selection preserves its staged body.
    network=import_module('experiments.perf.driver-upgrade.network')
    progress={}
    step=dict(index=1,commit='retained-source',stage='stage-01',staged=True,applied=False,
        functions=[dict(target='entry',program='entry',program_id=42,target_btf_id=7,
                        table_only=False,load_error=0,execution_tier='trusted')],operations=[],errors=[])
    network.merge_stream_progress(progress,holder.stream_progress(dict(transitions=[]),step))
    step.update(applied=True,bound_entries=1,selection_returncode=0,selection_errno=0)
    network.merge_stream_progress(progress,holder.stream_progress(dict(transitions=[dict(
        index=1,begin_ns=100,end_ns=200,returncode=0,errno=0)]),step))
    (failed/'stream-progress.json').write_text(json.dumps(progress))
    (failed/'guest').mkdir()
    (failed/'guest/segment-pg-check.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (failed/'guest/stream-0').mkdir()
    (failed/'guest/stream-0/publication.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        entry_loads=[dict(object='actual.o',program='failed-entry',program_id=0,load_error=-22,
            rejection='cannot find address for kernel function missing_callable\nfull detail')],
        functions=[dict(copies=[dict(load_ref=0)])])).encode()))
    execution=subprocess.run([sys.executable,ROOT/'experiments/final-real-applications/upstream-live-20261128/live-report.py',
        '--source',failed,'--out',report,'--primary','postgres','--stream-plan',plan],capture_output=True,text=True)
    assert execution.returncode==0,execution.stderr
    observed=json.loads((report/'summary.json').read_text())
    assert observed['any_entry_applied']==1 and observed['complete']is False
    assert observed['per_step'][0]['bound_entries']==1 and observed['pg_transaction_rows']is None
    assert observed['client_errors']==[dict(detail='connection closed')]
    assert observed['http_continuity_failures']==1
    assert observed['incomplete_run']['guest_application_returncodes']['segment-pg-check.rc']==0
    assert 'PostgreSQL check returned 0'in observed['incomplete_run']['integrity']
    assert observed['keys_checked']is None
    assert 'missing_callable'in observed['per_step'][0]['named_causes']
    from runtime.measure import host_contention as observations
    definitions=out/'stream-definitions.json';definitions.write_text(json.dumps([dict(program='entry',function='body')]))
    stop=out/'stream-stopped';stop.touch();counts=out/'program-counts.jsonl.gz'
    sample=dict(monotonic_ns=123,programs=[dict(id=42,name='entry',run_cnt=7)],errors=[])
    with patch.object(observations,'guest_program_snapshot',return_value=sample):
        observations.sample_guest_programs(definitions,stop,.1,counts)
    with gzip.open(counts,'rt')as stream:observed=json.loads(stream.read())
    assert observed['monotonic_ns']==123 and observed['programs'][0]['run_cnt']==7
    assert observed['positive_named_definitions_observed']==['body']
    # Exercise only the userspace witness. Host files cannot establish that
    # the frozen guest dispatched a private callback or retained BPF code.
    import time
    import tempfile
    witness=out/'callback-workload'
    # The test's regenerable file contents use node scratch, while its ready,
    # write and completion records remain with the retained control output.
    witness_files=Path(tempfile.mkdtemp(prefix='verify-callback-fixture-',dir='/var/tmp'))
    child=subprocess.Popen([sys.executable,holder.__file__,'--callback-workload',
        '--callback-root',str(witness_files),'--callback-output',str(witness/'records'),'--callback-rounds','1'])
    try:
        ready=witness/'records/ready.json'
        while not ready.exists() and child.poll() is None:time.sleep(.01)
        record=json.loads(ready.read_text())
        assert len(record['files'])==10 and not (witness/'records/writes.jsonl').exists()
        for file in record['files']:
            assert Path('/proc/'+str(child.pid)+'/fd/'+str(file['fd'])).stat().st_ino==file['inode']
        (witness/'records/go').touch()
        assert child.wait()==0
        writes=[json.loads(line) for line in (witness/'records/writes.jsonl').read_text().splitlines()]
        assert len(writes)==10 and all(row['bytes']==4096 for row in writes)
        assert {row['inode'] for row in writes}=={row['inode'] for row in record['files']}
        rows.append(dict(case='callback-workload-held-inodes',result='pass',
            detail='10 original open inodes and one round of10 post-barrier writes; host diagnostic only, no callback execution inferred'))
    finally:
        if child.poll() is None:child.terminate();child.wait()
    from types import SimpleNamespace
    network=import_module('experiments.perf.driver-upgrade.network')
    segment_args=SimpleNamespace(segment_seconds=30,
        within_boot_switches=10,build_data_disk=None,retain_stored_addresses=True,
        retained_version='candidate',callback_witness=True)
    script=network.segmented_publication_script(segment_args)
    assert '--load-verified-tiers' not in script
    assert script.index('wait "$loader_pid"')<script.index('touch /output/callback-witness/go')
    shell=out/'callback-segments.sh';shell.write_text(script)
    subprocess.run(['sh','-n',str(shell)],check=True)
    segment_args.load_verified_tiers=True
    mixed=network.segmented_publication_script(segment_args)
    assert '--jit-metadata --load-verified-tiers /switch/image.tsv' in mixed
    shell.with_name('verified-segments.sh').write_text(mixed)
    subprocess.run(['sh','-n',str(shell.with_name('verified-segments.sh'))],check=True)
    segment_args.update_stream=Path('/update-stream.json')
    streamed=network.segmented_publication_script(segment_args)
    assert '/bin/busybox setsid /usr/bin/python3.12 /segment-control.py' in streamed
    assert '$bb kill -KILL "-$loader_pid"' in streamed
    shell.with_name('stream-segments.sh').write_text(streamed)
    subprocess.run(['sh','-n',str(shell.with_name('stream-segments.sh'))],check=True)
    from experiments.perf.attribution.applications import observed_launch
    gzip_launch=observed_launch(streamed,compress_counts=True)
    assert '--output /output/program-counts.jsonl.gz' in gzip_launch
    subprocess.run(['sh','-n'],input=gzip_launch,text=True,check=True)
    rows.append(dict(case='callback-post-loader-barrier',result='pass',
        detail='post-rollback I/O follows the original loader exit; shell syntax valid; timed segment settings unchanged'))
    from tools.aot.prepare import census_tiers
    tiered=out/'tier-data';tiered.mkdir()
    plan_rows=[['a.o','entry','same','auto','a.frames','7','table'],
               ['a.o','entry','alias','auto','a.frames','8','table'],
               ['b.o','entry','same','auto','b.frames','9'],
               ['c.o','entry','unknown','auto','c.frames','10']]
    (tiered/'original.tsv').write_text(''.join('\t'.join(row)+'\n' for row in plan_rows))
    mapping={'image.tsv':str(tiered/'original.tsv'),'operations.tsv':'/retained/operations.tsv',
             'a.o':'/retained/a.o','b.o':'/retained/b.o','c.o':'/retained/c.o'}
    (tiered/'files.json').write_text(json.dumps(mapping))
    (tiered/'census.json').write_text(json.dumps([
        dict(object=obj,program='entry',function=fn,status=status)
        for obj,fn,status in [('a.o','same','verified'),('a.o','alias','verified'),('b.o','same','rejected')]]))
    result=census_tiers(tiered/'files.json',tiered/'census.json',tiered/'output')
    assert result['verified_requests']==1 and result['trusted_requests']==2
    changed=[line.split('\t') for line in (tiered/'output/image.tsv').read_text().splitlines()]
    assert [row[3] for row in changed]==['verified','verified','trusted','trusted']
    assert all(before[:3]+before[4:]==after[:3]+after[4:] for before,after in zip(plan_rows,changed))
    assert {k:v for k,v in json.loads((tiered/'output/files.json').read_text()).items() if k!='image.tsv'}=={k:v for k,v in mapping.items() if k!='image.tsv'}
    (tiered/'retry.json').write_text(json.dumps([
        dict(object='b.o',program='entry',function='same',status='verified'),
        dict(object='c.o',program='entry',function='unknown',status='verified')]))
    supplemented=census_tiers(tiered/'files.json',tiered/'census.json',tiered/'supplemented',
                             supplemental=[tiered/'retry.json'])
    assert supplemented['verified_requests']==2 and supplemented['trusted_requests']==1
    with(tiered/'supplemented/tier-requests.csv').open()as stream:joined=list(csv.DictReader(stream))
    assert next(row for row in joined if row['object']=='b.o')['census_status']=='rejected'
    assert next(row for row in joined if row['object']=='c.o')['census_source'].endswith('/retry.json')
    rows.append(dict(case='normal-census-runtime-tier-data',result='pass',
        detail='object/program/target correspondence keeps aliases together and distinguishes same names; absent rows remain separate, runtime bytes and binding columns unchanged'))

    # Each mutation represents a distinct unsatisfied premise, not a linter.
    cases = [
        ("stale-commit", "dependency_closure", lambda p, s, e: s.update(commit_snapshot=13)),
        ("stale-package", "dependency_closure", lambda p, s, e: p.update(snapshot=11)),
        ("missing-callee", "dependency_closure", lambda p, s, e: s["providers"][0].update(entries=[])),
        ("wrong-type-version", "dependency_closure", lambda p, s, e: s["providers"][0].update(types=["state:v2"])),
        ("wrong-scope", "dependency_closure", lambda p, s, e: s["providers"][0].update(scopes=["right"])),
        ("unknown-unit-closure", "dependency_closure", lambda p, s, e: p["units"][0].pop("requires")),
        ("missing-transitive-provider", "dependency_closure", lambda p, s, e: s["providers"][0].update(depends_on=["absent"])),
        ("unknown-transitive-edges", "dependency_closure", lambda p, s, e: s["providers"][0].pop("depends_on")),
        ("ambiguous-provider", "dependency_closure", lambda p, s, e: s["providers"].append(s["providers"][0])),
        ("missing-peer", "shared_effects", lambda p, s, e: s["co_running"].append(dict(id="other"))),
        ("unlabelled-source-pair", "shared_effects", lambda p, s, e: e["members"][0]["comparisons"][0].update(old={})),
        ("changed-effects", "shared_effects", lambda p, s, e: e["obligations"]["shared_effects"].update(status="open", reason="changed graph")),
        ("missing-authority", "shared_invariants", lambda p, s, e: p["writes"].append(dict(shared=True, type="state:v1", field="count", values=[1]))),
        ("unknown-alias", "shared_invariants", lambda p, s, e: p["writes"].append(dict(owner="left"))),
        ("unknown-layout", "shared_layout", lambda p, s, e: p["shared_types"].append(dict(name="state", layout=None))),
        ("missing-policy", "verified_policy", lambda p, s, e: s["rules"][0].pop("require_verified")),
        ("quiescence-only", "operation_boundary", lambda p, s, e: s["publication"].update(operation_boundary=False)),
        ("queued-reresolve", "operation_boundary", lambda p, s, e: s["queued"][0].update(decision="d2")),
        ("queued-no-lease", "operation_boundary", lambda p, s, e: s["decisions"][0].update(retained=False)),
        ("suspended-old-frame", "retirement", lambda p, s, e: s["operation"].update(unlink_order=["base"])),
        ("incomplete-callbacks", "retirement", lambda p, s, e: s["complete"].update(callbacks=False)),
        ("provider-before-dependent", "unlink_order", lambda p, s, e: (s["providers"][1].update(depends_on=["base"]), s["operation"].update(unlink_order=["base", "new"]))),
        ("live-dependent", "unlink_order", lambda p, s, e: (s["providers"][1].update(depends_on=["base"]), s["operation"].update(unlink_order=["base"]))),
        ("inverse-too-late", "rollback", lambda p, s, e: s["journals"][0].update(saved_before_publication=False)),
        ("wrong-inverse", "rollback", lambda p, s, e: s["journals"][0]["inverse"][0].update(after="new")),
        ("old-provider-gone", "rollback", lambda p, s, e: s["providers"][0].update(resident=False)),
        ("inverse-request-not-ready", "rollback", lambda p, s, e: s["journals"][0].update(remaining=["entry"])),
        ("inverse-provider-retiring", "rollback", lambda p, s, e: s["operation"].update(unlink_order=["base"])),
        ("foreign-journal-unknown", "rollback", lambda p, s, e: s["journals"].append(dict(version="foreign"))),
        ("foreign-journal-overlap", "rollback", lambda p, s, e: s["journals"].append(dict(version="foreign", patch=s["journals"][0]["patch"]))),
        ("entry-hole", "availability", lambda p, s, e: s["bindings"].pop()),
        ("duplicate-binding", "availability", lambda p, s, e: s["bindings"].append(s["bindings"][0])),
        ("wrong-entry-provider", "availability", lambda p, s, e: s["providers"][1].update(entries=[])),
    ]

    def check(case):
        name, obligation, mutate = case
        p, s, e = deepcopy((package, state, source))
        mutate(p, s, e)
        report = evaluate(p, s, base=out, source=e)
        value = report["obligations"][obligation]
        assert value["status"] == "open", (name, report)
        return dict(case=name, result="pass", detail=value["reason"])

    with ThreadPoolExecutor() as pool:
        rows.extend(pool.map(check, cases))

    # A new component is compared with declarations in the image. An empty
    # predecessor set does not establish the image's contract by itself.
    p, s, e = deepcopy((package, state, source))
    p.update(new_component=True, compared_versions=[])
    s["co_running"] = []
    s["component_contracts"] = [dict(id="entry-contract", scope="left", function="entry")]
    s["complete"]["component_contracts"] = True
    e["members"][0]["comparisons"][0]["old"]["version"] = "image-contract:entry-contract"
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_effects"]["status"] == "discharged"
    rows.append(dict(case="new-component-image-contract", result="pass", detail="declared image contract supplies the reference, independently of predecessors"))
    s["component_contracts"][0]["scope"] = "right"
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_effects"]["status"] == "open"
    s["component_contracts"] = []
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_effects"]["status"] == "open"
    rows.append(dict(case="new-component-missing-image-contract", result="pass", detail="missing or foreign-scope image declaration stays open"))
    s["component_contracts"] = [dict(id="entry-contract", scope="left", function="entry")]
    s["complete"]["component_contracts"] = False
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_effects"]["status"] == "open"
    rows.append(dict(case="new-component-incomplete-contract-inventory", result="pass", detail="known reference does not complete an unknown image contract inventory"))
    s["complete"]["component_contracts"] = True
    s["co_running"] = [dict(id="peer")]
    p["compared_versions"] = ["peer"]
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_effects"]["status"] == "open"
    rows.append(dict(case="new-component-missing-peer-comparison", result="pass", detail="image declaration does not replace an actual co-running source comparison"))
    s["co_running"] = []
    p["compared_versions"] = []
    p["writes"] = [dict(shared=True, type="state:v1", field="count", values=[1, 2])]
    s["authority"] = [dict(scope="left", type="state:v1", field="count")]
    s["contracts"] = [dict(version="image", scope="left", type="state:v1", field="count",
                           invariant=dict(kind="field_values", values=[0, 1, 2]))]
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_invariants"]["status"] == "discharged"
    s["contracts"][0]["invariant"]["values"] = [0, 1]
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_invariants"]["status"] == "open"
    s["contracts"] = []
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_invariants"]["status"] == "open"
    rows.append(dict(case="new-component-image-invariant-values", result="pass", detail="image contract must accept every shared write even with zero predecessors"))

    # Authoritative finite field contracts are sufficient; value ranges,
    # relational assertions and mere inverse function names are not proofs.
    p, s, e = deepcopy((package, state, source))
    p["writes"] = [dict(shared=True, type="state:v1", field="count", values=[1, 2])]
    s["authority"] = [dict(scope="left", type="state:v1", field="count")]
    s["contracts"] = [dict(version="old", type="state:v1", field="count", invariant=dict(kind="field_values", values=[0, 1, 2]))]
    report = evaluate(p, s, base=out, source=e)
    assert report["obligations"]["shared_invariants"]["status"] == report["obligations"]["rollback"]["status"] == "discharged"
    s["contracts"][0]["invariant"]["values"] = [0, 1]
    report = evaluate(p, s, base=out, source=e)
    assert report["obligations"]["shared_invariants"]["status"] == report["obligations"]["rollback"]["status"] == "open"
    rows.append(dict(case="finite-contract-and-old-acceptance", result="pass", detail="every proposed value, not just authorized field"))
    layout = dict(size=4, alignment=4, fields=[dict(name="count", offset=0, type="u32")])
    p["shared_types"] = [dict(name="state", layout=layout)]
    s["shared_types"] = deepcopy(p["shared_types"])
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_layout"]["status"] == "discharged"
    p["shared_types"][0]["layout"] = {**layout, "size": 8}
    p["migration"] = dict(forward="migrate", inverse="undo")
    assert evaluate(p, s, base=out, source=e)["obligations"]["shared_layout"]["status"] == "open"
    rows.append(dict(case="layout-and-named-migration", result="pass", detail="full layout equality; inverse name leaves changed layout open"))
    p, s, e = deepcopy((package, state, source))
    s["providers"][1]["depends_on"] = ["base"]
    s["operation"]["unlink_order"] = ["new", "base"]
    assert evaluate(p, s, base=out, source=e)["obligations"]["unlink_order"]["status"] == "discharged"
    rows.append(dict(case="dependent-first-order", result="pass", detail="order discharges independently of live-reference retirement"))
    s["rules"][0]["require_verified"] = True
    p["verdict"] = dict(csv="verdict.csv", where=dict(version="candidate"))
    verdict = out / "verdict.csv"
    verdict.write_text("version,function,published_verified,verify_rc,execution_tier,proof_skipped\ncandidate,entry,1,0,verified,0\n")
    assert evaluate(p, s, base=out, source=e)["obligations"]["verified_policy"]["status"] == "discharged"
    p["entries"].append(dict(program="other", entry="other"))
    assert evaluate(p, s, base=out, source=e)["obligations"]["verified_policy"]["status"] == "open"
    p["entries"].pop()
    verdict.write_text(verdict.read_text().replace("verified,0", "trusted,1"))
    assert evaluate(p, s, base=out, source=e)["obligations"]["verified_policy"]["status"] == "open"
    rows.append(dict(case="per-entry-verdict-without-trusted-skip", result="pass", detail="all entries required; trusted skipped record stays open"))

    # Real CLI / producer manifest shape, no compiler or kernel call. Preserve
    # all outputs for review, including an incomplete package's exit-zero report.
    (out / "image.tsv").write_text("object-0.o\tentry\tentry\tauto\t-\n")
    (out / "files.json").write_text(json.dumps({"image.tsv": "image.tsv"}))
    parsed, _ = load_package(out)
    assert parsed["producer_entries"][0]["entry"] == "entry"
    (out / "state.json").write_text(json.dumps(state))
    command = [sys.executable, "-m", "verifier.tools.componentizer.effects.obligations", "--package", str(out),
               "--state", str(out / "state.json"), "--out", str(out / "cli")]
    execution = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    (out / "cli-execution.json").write_text(json.dumps(dict(argv=command, rc=execution.returncode, stdout=execution.stdout, stderr=execution.stderr), indent=2) + "\n")
    assert execution.returncode == 0, execution.stderr
    report = json.loads((out / "cli/run-0/report.json").read_text())
    assert report["report_only"] is True
    assert len(report["versions"][0]["obligations"]) == 10
    assert all(v["status"] == "open" for v in report["versions"][0]["obligations"].values())
    rows.append(dict(case="producer-map-report-only-cli", result="pass", detail="10 open rows, exit 0, no source reader required"))
    (out / "description.json").write_text(json.dumps(dict(package, files="files.json")))
    parsed, _ = load_package(out / "description.json")
    assert parsed["units"] == package["units"] and len(parsed["producer_entries"]) == 1
    rows.append(dict(case="producer-map-with-unit-description", result="pass", detail="existing map and unit metadata consumed in place"))
    wrong = dict(package, files="files.json", entries=[])
    (out / "wrong-description.json").write_text(json.dumps(wrong))
    parsed, _ = load_package(out / "wrong-description.json")
    report = evaluate(parsed, state, base=out, source=source)
    assert all(v["status"] == "open" for v in report["obligations"].values())
    rows.append(dict(case="description-cannot-drop-producer-entry", result="pass", detail="mismatched entry inventory stays open"))
    missing_command = list(command)
    missing_command[missing_command.index("--state") + 1] = str(out / "unavailable-state.json")
    execution = subprocess.run(missing_command, cwd=ROOT, capture_output=True, text=True)
    assert execution.returncode == 0, execution.stderr
    report = json.loads((out / "cli/run-1/report.json").read_text())
    assert all(v["status"] == "open" and "evidence unavailable" in v["reason"] for v in report["versions"][0]["obligations"].values())
    rows.append(dict(case="unavailable-state-report-only", result="pass", detail="unreadable input reports ten open rows and exits zero"))
    if reader and checker:
        # Exercise the new CLI's route into the actual existing source reader
        # and differential comparator, using committed read-only LLVM IR.
        p = deepcopy(package)
        p["units"][0]["function"] = "selected_read"
        p["entries"][0]["program"] = "selected_read"
        origin = dict(function="selected_read", git=dict(ref="HEAD", path="experiments/usecases/uc1-specialized/codegen/e2-whole-chain/chain.ll"))
        p["members"] = [dict(function="selected_read", old=[dict(origin, version="old")], new=origin)]
        (out / "source-image.tsv").write_text("object-0.o\tselected_read\tentry\tauto\t-\n")
        p["files"] = {"image.tsv": "source-image.tsv"}
        (out / "source-description.json").write_text(json.dumps(p))
        source_command = list(command)
        source_command[source_command.index("--package") + 1] = str(out / "source-description.json")
        source_command.extend(["--reader", str(Path(reader).resolve()), "--checker", str(Path(checker).resolve())])
        execution = subprocess.run(source_command, cwd=ROOT, capture_output=True, text=True)
        (out / "source-cli-execution.json").write_text(json.dumps(dict(argv=source_command, rc=execution.returncode,
                 stdout=execution.stdout, stderr=execution.stderr), indent=2) + "\n")
        assert execution.returncode == 0, execution.stderr
        report = json.loads((out / "cli/run-2/report.json").read_text())
        effect = report["versions"][0]["obligations"]["shared_effects"]
        comparisons = effect["source"]["members"][0]["comparisons"]
        assert comparisons and comparisons[0]["old"]["version"] == "old", report
        assert Path(comparisons[0]["evidence"]).is_file()
        rows.append(dict(case="binding-cli-existing-differential-source-path", result="pass", detail="real reader/comparator diagnostics retained, no compilation"))
        p.update(new_component=True, compared_versions=[])
        p["members"][0]["old"] = []
        p["members"][0]["owned_addresses"] = ["proposed-private-field"]
        s = deepcopy(state)
        s["co_running"] = []
        s["component_contracts"] = [dict(id="read-contract", scope="left", function="selected_read", source=origin)]
        s["complete"]["component_contracts"] = True
        (out / "new-component-state.json").write_text(json.dumps(s))
        (out / "source-description.json").write_text(json.dumps(p))
        source_command[source_command.index("--state") + 1] = str(out / "new-component-state.json")
        execution = subprocess.run(source_command, cwd=ROOT, capture_output=True, text=True)
        (out / "new-component-cli-execution.json").write_text(json.dumps(dict(argv=source_command, rc=execution.returncode,
                 stdout=execution.stdout, stderr=execution.stderr), indent=2) + "\n")
        assert execution.returncode == 0, execution.stderr
        report = json.loads((out / "cli/run-3/report.json").read_text())
        effect = report["versions"][0]["obligations"]["shared_effects"]
        comparisons = effect["source"]["members"][0]["comparisons"]
        assert comparisons and comparisons[0]["old"]["version"] == "image-contract:read-contract", report
        captured = json.loads((out / "cli/run-3/package.json").read_text())
        assert captured["members"][0]["old"] == []
        assert Path(comparisons[0]["evidence"]).is_file()
        rows.append(dict(case="new-component-differential-image-contract-cli", result="pass", detail="real source reference comes from image state, with an empty replaced-version list"))
    rows.extend(receipt_controls(out / "receipts"))
    from verifier.tools.componentizer.effects.sites import notes, replay
    n = notes("func#0 relies on verifier option C; name='entry'\n"
              "; source expression\n7: (79) r1 = *(u64 *)(r2 +0)\n"
              "func#0 relies on verifier option A; name='entry'\n")
    assert n[0]["instruction_index"] is None
    assert n[1]["instruction_index"] == 7 and n[1]["source_comment"] == "source expression"
    rows.append(dict(case="site-note-printed-instruction", result="pass", detail="startup has no PC; event keeps actual printed PC and source comment"))
    assert n[1]["emitter_coverage"] == "first use per subprogram"
    assert notes("8: (79) r1 = *(u64 *)(r2 +0)\n") == []
    rows.append(dict(case="site-note-deduplicated-coverage", result="pass", detail="missing repeated A note supplies no negative site evidence"))
    missing = replay(dict(requests=[dict(id="absent", files=str(out / "absent-files.json"), functions=["entry"])]),
                     out, out / "replay", "aot", dry_run=True)
    assert missing["status"] == "inputs_unavailable" and not missing["guest"] and not missing["build"]
    rows.append(dict(case="site-replay-absent-package", result="pass", detail="exact missing input reported; no build or guest"))
    from verifier.tools.componentizer.effects.sites import unique_input_names
    folder = out / 'same-basename'
    folder.mkdir()
    mapping = {'part-0/object-0.o': '/retained/first.o', 'part-1/object-0.o': '/retained/second.o',
               'image.tsv': str(folder / 'image.tsv')}
    (folder / 'files.json').write_text(json.dumps(mapping))
    (folder / 'image.tsv').write_text('part-0/object-0.o\tentry\tentry\tauto\t-\npart-1/object-0.o\tentry\tentry\tauto\t-\n')
    (folder / 'origins.json').write_text(json.dumps([dict(object=name, source_object='object-0.o')
                                                    for name in list(mapping)[:2]]))
    unique_input_names(dict(files=str(folder / 'files.json'), origins=str(folder / 'origins.json')))
    renamed = json.loads((folder / 'files.json').read_text())
    assert len({Path(key).name for key in renamed if key != 'image.tsv'}) == 2
    assert set(renamed.values()) == set(mapping.values())
    assert all(row['source_object'] == 'object-0.o' for row in json.loads((folder / 'origins.json').read_text()))
    rows.append(dict(case='site-distinct-loader-basenames', result='pass', detail='data names distinguish variants; retained object paths stay unchanged'))
    rows.extend(operation_record_controls())
    rows.extend(bytecode_controls())
    rows.extend(provenance_controls())
    rows.extend(boundary_controls())
    from verifier.tools.componentizer.effects.trace import normalized_functions, operand
    import struct
    submitted = dict(index=0, function='entry', program_start=0,
                     code=struct.pack('<BBhi', 0xb7, 12, 0, 0) + struct.pack('<BBhi', 0x85, 0x40, 0, 999) + struct.pack('<BBhi', 0x95, 0, 0, 0),
                     calls={}, types={}, lines=[])
    normalized = normalized_functions('subprog#0 entry:\n  0: (b7) r1 = 1\n  1: (85) call helper#154\n  2: (95) exit\nEND\n', [submitted])[0]
    assert normalized['calls'] == {1: 'helper'} and normalized['code'] != submitted['code']
    rows.append(dict(case='site-normalized-stream-is-separate', result='pass', detail='expanded ABI markers use kernel listing PCs, not submitted PCs'))
    event = notes('35: (b4) w2 = 1\nfunc#0 relies on verifier option E; name=\'entry\'\nkernel protocol loop state covered at insn 36\n')[0]
    assert event['instruction_index'] == 36 and event['loop_index_explicit']
    rows.append(dict(case='site-explicit-loop-index', result='pass', detail='E state coverage identifies the actual next instruction'))
    assert operand(0xc3, 'r0 = atomic_cmpxchg((u32 *)(r7 +52), r0, r2)')[0] == (7, 2, 52, 241)
    assert operand(0xc3,'lock *(u32 *)(r8 +112) += r1')[0] == (8,1,112,0)
    assert operand(0xdb,'lock *(u64 *)(r5 +1056) |= r2')[0] == (5,2,1056,0x40)
    rows.append(dict(case='site-normalized-atomic-operands', result='pass', detail='numeric opcode and printed CAS operands retained'))
    assert operand(0xdb,'r0 = atomic64_cmpxchg((u64 *)(r1 +0), r0, r2)')[0] == (1,2,0,241)
    assert operand(0xbf,'r8 = (s32)r1')[0] == (8,1,32,0)
    assert operand(0x85,'call pc+192')[0] == (0,1,0,192)
    assert operand(0x8d,'callx r2')[0] == (0,0,0,2)
    listing='subprog#0 entry:\n'+''.join('%3d: (b7) r0 = 0\n'%i for i in range(101))+'101: (95) exit\nEND\n'
    assert len(normalized_functions(listing,[submitted])[0]['code']) == 102*8
    rows.append(dict(case='site-three-digit-listing-and-extended-operands',result='pass',detail='PC100 onward, atomic64, signed move and call encodings retain numeric operands'))
    a = dict(function='entry', coverage='mapped', source=dict(file='unit.c', source='', line=1, column=2))
    b = dict(a, source=dict(file='unit.c', source='', line=2, column=2))
    from verifier.tools.componentizer.effects.sites import same_site
    assert not same_site(a, b)
    rows.append(dict(case='site-empty-source-uses-coordinates', result='pass', detail='empty BTF source text cannot erase line identity'))
    with (out / "results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["case", "result", "detail"])
        writer.writeheader()
        writer.writerows(rows)
    return rows


def boundary_controls():
    import struct
    from verifier.tools.componentizer.effects.bytecode import analyze, member
    from verifier.tools.componentizer.effects.boundary import observe, order_witness, source_store_witnesses
    rows = []
    line = dict(side='after',file='unit.c',line=10,source='p->state.value = 0;',scope='void entry(struct object *p)',hunk=1,changed=True)
    written = dict(function='entry',instruction=1,access_width=4,field_path=[['argument',1],['object','state',0,64],['state','value',0,32]],operation_term=['constant',0])
    program = dict(origin=dict(function='entry'),parameter_names={'entry':['p']},writes=[written],reached_sources=[dict(function='entry',instruction=1)])
    assert source_store_witnesses(program,[line],{'unit.c':line['source']},'after')[0]['instruction'] == 1
    assert not source_store_witnesses(dict(program,reached_sources=[]),[line],{'unit.c':line['source']},'after')
    assert not source_store_witnesses(program,[line],{'unit.c':line['source']+'\np -> state.value=0;'},'after')
    assert not source_store_witnesses(program,[dict(line,scope='void other(void)')],{'unit.c':line['source']},'after')
    assert not source_store_witnesses(dict(program,writes=[dict(written,access_width=1)]),[line],{'unit.c':line['source']},'after')
    rows.append(dict(case='boundary-unique-visited-field-assignment',result='pass',detail='BTF parameter/field/literal anchors survive shifted source lines; duplicates, wrong scope and unvisited writes stay unresolved'))
    types = {1: dict(kind=1, name='u32', target=4),
             2: dict(kind=4, name='object', target=4, fields=[dict(name='counter', type=1, offset_bits=0)]),
             3: dict(kind=2, target=2), 4: dict(kind=2, target=0),
             5: dict(kind=13, target=4, payload=struct.pack('<II', 0, 3)),
             6: dict(kind=12, name='lookup', target=5), 7: dict(kind=12, name='entry', target=5)}
    def pack(items):
        return b''.join(struct.pack('<BBhi', op, dst | src << 4, off, imm) for op, dst, src, off, imm in items)
    items = [(0x85,0,0,0,10),(0xbf,7,0,0,0),(0x15,7,0,3,0),(0x45,7,0,2,1),(0x61,1,7,0,0),(0x95,0,0,0,0),(0x95,0,0,0,0)]
    function = dict(function='entry', types=types, calls={0:'lookup'}, lines=[])
    table = dict(return_views=[dict(id='view',callee='lookup',type='object',exclude_values=[],tag_mask=1)])
    analysis = analyze(pack(items), call_names=function['calls'], call_arity={'lookup':1})
    views, _ = observe(function, analysis, table, types)
    assert views[0]['status'] == 'conditional_view' and views[0]['missing'] == []
    rows.append(dict(case='boundary-guarded-return-view', result='pass', detail='NULL and value-tag guards justify the attempted object view conditionally'))
    items[3] = (0xbf,1,1,0,0)
    analysis = analyze(pack(items), call_names=function['calls'], call_arity={'lookup':1})
    views, _ = observe(function, analysis, table, types)
    assert views[0]['status'] == 'rejected' and 'tag_clear' in views[0]['missing']
    rows.append(dict(case='boundary-missing-tag-guard', result='pass', detail='new view cannot inherit the original tag premise'))
    flow = analyze(pack([(0xb7,0,0,0,0)]*3+[(0x95,0,0,0,0)]))
    initial, acquire, confirm = [dict(instruction=pc, kind=kind) for pc,kind in [(0,'initial_lookup'),(2,'acquire_attempt'),(3,'confirm_lookup')]]
    assert order_witness(flow, [initial, acquire, confirm]) is None
    witness = order_witness(flow, [initial, acquire, dict(confirm,instruction=1)])
    assert witness and witness['path'] == [0,1]
    rows.append(dict(case='boundary-reload-before-attempt', result='pass', detail='abstract path reaches confirmation before even attempting acquisition'))
    observed = dict(function='entry',types=types,calls={},lines=[dict(instruction=1,file='unit.c',line=5,
        source='if (old != reload())',correspondence='kernel normalized linfo observation')])
    branch = analyze(pack([(0xb7,0,0,0,0),(0x1d,0,1,0,0),(0x95,0,0,0,0)]))
    selectors = dict(event_templates=[dict(id='inline',source=dict(file='unit.c',expression='if (old != reload())'),opcodes=[29,93],kind='confirm_lookup')])
    assert observe(observed,branch,selectors,types)[1][0]['instruction'] == 1
    observed['lines'][0]['source'] += ' {'
    assert observe(observed,branch,selectors,types)[1][0]['instruction'] == 1
    observed['lines'][0]['correspondence'] = 'unique unchanged numeric instruction; normalization attribution'
    assert observe(observed,branch,selectors,types)[1] == []
    rows.append(dict(case='boundary-inline-expression-witness',result='pass',detail='source annotation requires observed normalized linfo plus the comparison opcode'))
    atom = analyze(pack([(0xb7,0,0,0,9),(0xb7,2,0,0,7),(0xc3,1,2,0,241),(0xc3,1,2,0,1),(0x95,0,0,0,0)]))
    assert atom['states'][3][1][0] == ('load',('arg',1),0,4)
    assert atom['states'][4][1][2] == ('load',('arg',1),0,4)
    rows.append(dict(case='boundary-atomic-result-registers',result='pass',detail='atomic result registers replace their pre-operation values before guard analysis'))
    high = analyze(pack([(0xbf,12,1,0,0),(0x15,12,0,1,0),(0x61,0,12,0,0),(0x95,0,0,0,0)]))
    assert high['states'][2][1][12] == ('arg',1)
    rows.append(dict(case='boundary-normalized-native-registers',result='pass',detail='explicit r12 copy is tracked; extended entry registers remain unknown'))
    code = pack([(0xbf,6,1,0,0),(0x85,0,0,0,10),(0xbf,7,0,0,0),(0xbf,1,6,0,0),(0x85,0,0,0,10),(0xbf,8,0,0,0),(0x95,0,0,0,0)])
    analysis = analyze(code,call_names={1:'lookup',4:'lookup'},call_arity={'lookup':1},call_origins={1:('site',1),4:('site',2)})
    assert analysis['states'][6][1][7] != analysis['states'][6][1][8]
    rows.append(dict(case='boundary-distinct-return-instances', result='pass', detail='a guard on one call does not certify another return'))
    union = {1:dict(kind=1,name='u32',target=4),2:dict(kind=5,name='u',target=4,
        fields=[dict(name='a',type=1,offset_bits=0),dict(name='b',type=1,offset_bits=0)]),
        3:dict(kind=4,name='wrapper',target=4,fields=[dict(name='',type=2,offset_bits=0)])}
    assert member(union,3,0,4) is None
    rows.append(dict(case='boundary-union-is-not-a-wide-grant', result='pass', detail='unresolved nested union keeps field authority unresolved'))
    return rows


def provenance_controls():
    from verifier.tools.componentizer.effects.sites import compare_sites, notes, patch_lines, changed_notes, self_records, replay_requests, align_fix_notes, source_path, fix_note_totals, projected_lines, projected_note_delta, merge_replays, fix_pair_summary, matching_originals
    rows = []
    self_row = dict(object='entry.o',program='entry',function='entry',status='incomplete',control_status='verified',log_truncated=True)
    function = dict(function='entry',code=b'original',types={1:{'name':'object'}})
    assert self_records([self_row],[function])[0]['status'] == 'accepted'
    assert self_records([self_row],[])[0]['status'] == 'open'
    assert self_records([dict(self_row,status='rejected')],[function])[0]['status'] == 'open'
    rows.append(dict(case='site-original-artifact-reflexivity',result='pass',detail='same retained body/BTF and normal acceptance; missing artifacts and contradictory refusal stay open'))
    requests, selection = replay_requests(dict(requests=[dict(files='{tree}/raw/{image}/files.json',id='retained')]),Path('/retained'), 'aot')
    assert requests[0]['files'] == '/retained/raw/aot/files.json' and selection is None
    rows.append(dict(case='site-retained-map-arm-selection',result='pass',detail='image-specific existing maps are selected as data'))
    prior = dict(id='fix/entry',image='native',verdict='incomplete',origin=dict(id='fix/entry',function='entry',variant='old-0',object='old-name.o',entry=90))
    replayed = dict(prior,verdict='rejected',origin=dict(prior['origin'],object='new-name.o',entry=0))
    merged = merge_replays([prior],[replayed])
    assert len(merged)==1 and merged[0]['verdict']=='rejected' and merged[0]['prior_observations'][0]['verdict']=='incomplete'
    sibling = dict(prior,origin=dict(prior['origin'],function='second'))
    grouped = merge_replays([prior,sibling],[replayed])
    assert len(grouped)==2 and grouped[1]['verdict']=='incomplete'
    for row in (prior,sibling):
        candidate = dict(row, baseline=prior['id'])
        assert matching_originals([prior,sibling],candidate)==[row]
    for originals,new_rows in (([dict(prior,verdict='verified')],[replayed]),([prior],[dict(replayed,origin=dict(replayed['origin'],variant='other'))])):
        try:
            merge_replays(originals,new_rows)
        except ValueError:
            pass
        else:
            raise AssertionError('completed controls and unrelated retained variants cannot be replaced by replay selection')
    rows.append(dict(case='site-incomplete-replay-join',result='pass',detail='version/image/function selects one baseline and replay across guest-local basenames; sibling functions and prior history remain distinct'))
    edits = [dict(side='after',file='unit.c',line=10,source='value = lookup();')]
    located = dict(sites=[dict(instruction=1,source=dict(file='/projected/unit.c',line=99,source='value = lookup();'))])
    aligned,gaps = align_fix_notes(located,edits,{'unit.c':'value = lookup();\n'},'after')
    assert not gaps and aligned['sites'][0]['source']['line'] == 10
    assert aligned['sites'][0]['source']['compiled_location']['line'] == 99
    assert align_fix_notes(located,edits,{'unit.c':'value = lookup();\nvalue = lookup();\n'},'after')[1]
    rows.append(dict(case='site-fix-projected-source-alignment',result='pass',detail='unique complete source statement joins projected coordinates; duplicate statements stay open'))
    projected = patch_lines('--- a/unit.c\n+++ b/unit.c\n@@ -1,3 +1,2 @@ entry\n head\n-old\n tail\n@@ -8,2 +7,3 @@ entry\n start\n+added\n end\n',context=True)
    snapshots = {'unit.c':'prefix\nhead\ntail\nbetween\nstart\nadded\nend\n'}
    actual = projected_lines(projected,snapshots)
    assert next(row['compiled_line'] for row in actual if row['source']=='old') == 3
    assert next(row['compiled_line'] for row in actual if row['source']=='start' and row['side']=='before') == 6
    assert next(row['compiled_line'] for row in actual if row['source']=='added') == 6
    for source in ('head\ntail\nhead\ntail\nstart\nadded\nend\n','head\nwrong\ntail\nstart\nadded\nend\n'):
        try:
            projected_lines(projected,{'unit.c':source})
        except ValueError:
            pass
        else:
            raise AssertionError('ambiguous or missing complete producer context must remain unresolved')
    rows.append(dict(case='site-retained-reverse-projection-context',result='pass',detail='exact complete hunks recover both compiled coordinates with earlier reverse shifts; ambiguous/absent context stays unresolved'))
    fixed = dict(side='after',file='unit.c',line=2,source='changed();',hunk=1)
    note = dict(instruction=1,option='C',source=dict(file='unit.c',line=99))
    old = dict(log_level=15,verdict='verified',sites=[])
    new = dict(log_level=15,verdict='rejected',sites=[note])
    prefix = dict(paired_prefix_hunks=[1],unresolved_note_sources=[],halves=[
        dict(notes=[],reached_changed=[],reached_context=[fixed]),
        dict(notes=[dict(fixed_lines=[fixed])],reached_changed=[fixed],reached_context=[])])
    observed = projected_note_delta(old,new,prefix,[fixed])
    assert observed['status']=='observed_prefix' and observed['added'][0]['source']['line']==2
    assert observed['added'][0]['source']['compiled_location']['line']==99
    assert projected_note_delta(old,new,dict(prefix,unresolved_note_sources=[dict(option='A',instruction=0)]),[fixed])['status']=='open'
    rows.append(dict(case='site-projected-prefix-note-delta',result='pass',detail='reached refusal prefix retains changed-line notes and original coordinates; source-zero notes retain an open delta'))
    assert source_path('/project/old/source/mm/unit.c',{'mm/unit.c'}) == 'mm/unit.c'
    assert source_path('/project/old/source/mm/unit.c',{'other.c'}) == '/project/old/source/mm/unit.c'
    rows.append(dict(case='site-source-path-namespace',result='pass',detail='producer source prefix is normalized only to an existing Git path'))
    totals = fix_note_totals([dict(pair=1,status='observed',added=[1]),dict(pair=1,status='open'),dict(pair=2,status='open'),dict(pair=3,status='observed')])
    assert totals['requested_pairs'] == 3 and totals['observed_delta_pairs'] == ['1']
    assert totals['open_pairs'] == ['2'] and totals['observed_zero_pairs'] == ['3'] and totals['pairs_with_unresolved_variants'] == ['1','2']
    assert fix_note_totals([dict(pair=4,status='observed_prefix',unpaired_hunks=[2])])['open_pairs'] == ['4']
    summary = fix_pair_summary(dict(programs=[],fix_note_deltas=[dict(pair=7,commit='revision',function='entry',status='observed'),dict(pair=7,commit='revision',function='entry',status='observed')]))
    assert len(summary)==1 and summary[0]['variants']==2 and summary[0]['category']=='observed_zero'
    rows.append(dict(case='site-fix-pair-versus-variant-count',result='pass',detail='TU variants share one requested pair; unresolved variants remain explicit beside observed witnesses'))
    site = dict(function='entry', instruction=0, source=dict(file='unit.c', source='p->value', line=1),
                coverage='mapped', opcode=0x79, access_width=8, field_path=[['node', 'value', 0, 64]],
                guards=[['nonnull', 'arg1']], option='B', operation_term=None)
    original = dict(verdict='verified', sites=[site], coverage_gaps=[], writes=[], stack_reads=[])
    old = dict(original,sites=[dict(site,source=dict(file='unit.c',line=10,source=''))])
    moved = dict(original,sites=[dict(site,source=dict(file='unit.c',line=20,source=''))])
    assert compare_sites(old,moved)['status']=='open'
    zero = dict(original,sites=[dict(site,source=dict(file='unit.c',line=0,source=''))])
    assert compare_sites(zero,zero)['status']=='open'
    returned = dict(site,source=dict(file='unit.c',line=10,source=''),field_path=[['return','acquire',[],['unit.c',10]]])
    relocated = dict(returned,field_path=[['return','acquire',[],['unit.c',20]]])
    assert compare_sites(dict(original,sites=[returned]),dict(original,sites=[relocated]))['status']=='open'
    rows.append(dict(case='site-shifted-empty-debug-correspondence',result='pass',detail='identical operation/path/guards with shifted or source-zero locations requires source correspondence; it grants no inheritance and invents no changed premise'))
    assert compare_sites(dict(original,coverage_gaps=['old alias']),dict(original,sites=[],calls=[],writes=[],stack_reads=[]))['status'] == 'accepted'
    assert compare_sites(dict(original,coverage_gaps=['old alias']),dict(original,calls=[{}]))['status'] == 'open'
    rows.append(dict(case='site-eliminated-sensitive-operations',result='pass',detail='effect-free replacement inherits no old alias gaps; retained operations still need correspondence'))
    unknown_writes = dict(original,submitted_inputs=[],write_inventory_recorded=False)
    assert compare_sites(unknown_writes,dict(original,writes=[dict(site,field_path=[['new','field']])]))['status'] == 'open'
    unknown_address = dict(original,writes=[dict(site,field_path=None)])
    changed_write = dict(original,writes=[dict(site,field_path=[['new','field']],memory_span=dict(root=[['argument',1]],start=8,end=16))])
    assert compare_sites(unknown_address,changed_write)['status']=='open'
    disjoint = dict(unknown_address,writes=[dict(unknown_address['writes'][0],memory_span=dict(root=[['argument',1]],start=0,end=4))])
    assert compare_sites(disjoint,changed_write)['status']=='rejected'
    overlap = dict(unknown_address,writes=[dict(unknown_address['writes'][0],memory_span=dict(root=[['argument',1]],start=12,end=16))])
    assert compare_sites(overlap,changed_write)['status']=='open'
    rows.append(dict(case='site-original-write-inventory-required',result='pass',detail='missing original inventory cannot establish a new field write'))
    unresolved_old = deepcopy(original)
    unresolved_old['sites'][0]['coverage'] = 'BTF unresolved'
    assert compare_sites(unresolved_old,deepcopy(original))['status'] == 'open'
    assert compare_sites(dict(original,comparison_input_error='missing original capture'),dict(original,sites=[dict(site,source=dict(file='new.c'))]))['status'] == 'open'
    rows.append(dict(case='site-missing-original-evidence',result='pass',detail='unresolved possible original correspondence is open, not evidence of a new site'))

    def check(name, candidate, expected, **kwargs):
        result = compare_sites(original, candidate, **kwargs)
        assert result['status'] == expected, (name, result)
        rows.append(dict(case=name, result='pass', detail='original-site policy: ' + expected))

    check('site-original-guard-preserved', deepcopy(original), 'accepted')
    changed = deepcopy(original)
    changed['sites'][0]['guards'] = []
    check('site-deleted-guard', changed, 'rejected')
    grant = dict(changed['sites'][0], origin='explicit reviewed boundary contract')
    check('site-explicit-boundary-grant', changed, 'accepted', contracts=dict(site_grants=[grant]))
    changed = deepcopy(original)
    changed['sites'][0]['field_path'][0][1] = 'other'
    check('site-new-field-access', changed, 'rejected')
    changed = deepcopy(original)
    changed['sites'][0]['operation_term'] = ['constant', 7]
    check('site-changed-value', changed, 'rejected')
    changed = deepcopy(original)
    changed['sites'][0]['coverage'] = 'unresolved BTF path'
    check('site-unknown-is-open', changed, 'open')
    changed = deepcopy(original)
    changed['sites'].append(deepcopy(site))
    check('site-original-event-used-once', changed, 'rejected')
    changed = deepcopy(original)
    changed['stack_reads'] = [dict(site, stack=dict(status='uninitialized'))]
    check('site-new-uninitialized-read', changed, 'rejected')
    changed = deepcopy(original)
    changed['writes'] = [dict(site)]
    check('site-new-shared-write', changed, 'rejected')
    check('site-explicit-write-grant', changed, 'accepted', contracts=dict(write_grants=[dict(site, origin='reviewed field contract')]))
    changed = deepcopy(original)
    changed.update(verdict='incomplete', control_status='verified')
    check('site-original-self-control', changed, 'accepted', identical=True)
    changed.update(verdict='rejected', load_error=-13)
    check('site-stock-rejection-retained', changed, 'rejected', identical=True)
    changed.update(verdict='incomplete', control_status='rejected', control_load_error='-13')
    check('site-control-error-string', changed, 'rejected')
    changed = deepcopy(original)
    changed['calls'] = [dict(target='acquire'), dict(target='reload')]
    changed['control_flow'] = [dict(function='entry', nodes=[dict(instruction=0, call='reload', successors=[1]),
        dict(instruction=1, call='acquire', successors=[])])]
    contract = dict(protocols=[dict(id='ref-before-reload', function='entry', kind='call_order', before='acquire', after='reload')])
    check('site-boundary-order-counterexample', changed, 'rejected', contracts=contract)
    changed['control_flow'][0]['nodes'][0]['call'] = 'acquire'
    changed['control_flow'][0]['nodes'][1]['call'] = 'reload'
    check('site-order-alone-leaves-pairing-open', changed, 'open', contracts=contract)
    changed = deepcopy(original)
    changed['sites'][0]['guards'] = []
    original['log_truncated'] = True
    check('site-truncated-original-is-open', changed, 'open')
    original['log_truncated'] = False
    original['sites'][0]['option'] = changed['sites'][0]['option'] = 'A'
    original['coverage_gaps'] = ['A notes are first-use-per-subprogram; later sites need mapping']
    check('site-deduplicated-original-is-open', changed, 'open')
    assert notes('; const char *s = "relies on verifier option B";') == []
    rows.append(dict(case='site-source-text-is-not-an-emitter', result='pass', detail='source comments do not create verifier notes'))
    edits = patch_lines('--- a/unit.c\n+++ b/unit.c\n@@ -1,1 +1,1 @@\n-old\n+new\n')
    assert [edit['side'] for edit in edits] == ['before', 'after']
    first = dict(log_level=15, log_truncated=False, sites=[dict(site, source=dict(file='unit.c', line=1, source='old'))])
    last = dict(log_level=15, log_truncated=False, sites=[])
    delta = changed_notes(first, last, edits)
    assert len(delta['removed']) == 1 and delta['added'] == []
    rows.append(dict(case='site-fix-lines-note-delta', result='pass', detail='actual diff lines select emitted-note removal'))
    first['log_truncated'] = True
    assert changed_notes(first, last, edits)['status'] == 'open'
    rows.append(dict(case='site-partial-fix-log-is-open', result='pass', detail='partial log cannot establish absence of a note'))
    first['fixed_lines_reached'] = last['fixed_lines_reached'] = [dict(file='unit.c',line=1)]
    assert changed_notes(first,last,edits)['status'] == 'observed_prefix'
    rows.append(dict(case='site-fixed-line-prefix-observation',result='pass',detail='reached fixed lines allow a bounded emitted-note observation; unfinished remainder stays separate'))
    return rows


def operation_record_controls():
    from verifier.tools.componentizer.effects.switch_records import assess,trace_records,loss_state
    rows=[]
    def event(kind,time,pid=1,**fields):return dict(kind=kind,time_ns=time,pid=pid,**fields)
    enter=dict(version=1,task='t1',object='f1')
    records=[event('scope',0,scope='selected'),event('outer_enter',10,**enter),event('work_queue',11,work='w'),
        event('transition_begin',20,cycle=0,selection=2),event('transition_end',30,cycle=0,selection=2,rc=0),
        event('work_start',31,pid=9,work='w'),event('inner_enter',40,**enter),
        event('work_end',45,pid=9,work='w'),event('outer_exit',50,**enter)]
    result=assess(records)
    assert result['counts']['paired_selected_operations']==1 and result['counts']['mixed_selected_operations']==0
    assert result['counts']['operations_spanning_transition']==1 and result['counts']['deferred_completed_after_switch']==1
    assert result['coverage']=='observed'
    probed=assess(records+[event('probe',32,scope='selected',start_ns=19,end_ns=32),
        event('probe',20,scope='peer',start_ns=15,end_ns=20)])
    assert probed['switches'][0]['selected_probe_gap_ns']==13 and probed['switches'][0]['peer_probe_gap_ns'] is None
    assert result['quiescent_pause']['status']=='open' and result['deferred_version_inheritance']['status']=='open'
    rows.append(dict(case='operation-retained-version-and-work',result='pass',detail='one actually paired operation/work crosses a complete transition; control time is separate from pause and callback decisions'))
    changed=[dict(r,version=2) if r['kind']=='inner_enter' else r for r in records]
    assert assess(changed)['counts']['mixed_selected_operations']==1
    rows.append(dict(case='operation-mixed-version',result='pass',detail='inner version change within the same task/object operation is counted'))
    peer=[dict(r,scope='peer') if r['kind']=='scope' else r for r in records]
    assert assess(peer)['counts']['other_scope_entries']==2
    rows.append(dict(case='operation-other-scope-execution',result='pass',detail='both observed entry sites count outside the selected scope'))
    lost=assess(records+[event('loss',0)])
    assert lost['coverage']=='open' and lost['counts']['loss']==1
    stats=dict(cpu=0,overrun=0,**{'commit overrun':0,'dropped events':0})
    assert loss_state([stats],1)['status']=='observed' and loss_state([stats],4)['status']=='open'
    assert loss_state([dict(stats,overrun=1)],1)['status']=='open'
    assert assess([])['coverage']=='open'
    assert assess(records[:-1])['counts']['unfinished_operations']==1
    rows.append(dict(case='operation-empty-loss-and-unfinished',result='pass',detail='missing samples and partial/lost captures remain open instead of zero-mixture success'))
    reused=records+[event('outer_enter',60,**enter),event('work_queue',61,work='w'),event('work_start',62,pid=9,work='w'),
        event('transition_begin',70,cycle=1,selection=1),event('transition_end',80,cycle=1,selection=1,rc=0),
        event('inner_enter',90,**enter),event('work_end',95,pid=9,work='w'),event('outer_exit',100,**enter)]
    result=assess(reused)
    assert result['counts']['deferred_completed_after_switch']==2 and len(result['work_completions'])==2
    rows.append(dict(case='operation-work-address-generations',result='pass',detail='reused work address retains separate queue/execution generations'))
    timer=[event('scope',0,scope='selected'),event('work_queue',1,work='hrtimer:t'),event('work_cancel',2,work='hrtimer:t'),
        event('work_queue',3,work='hrtimer:t'),event('transition_begin',4,cycle=0,selection=2),
        event('transition_end',5,cycle=0,selection=2,rc=0),event('work_start',6,pid=9,work='hrtimer:t'),event('work_end',7,pid=9,work='hrtimer:t')]
    result=assess(timer)
    assert result['counts']['cancelled_selected_work']==1 and result['counts']['deferred_completed_after_switch']==1
    assert result['counts']['operation_owned_deferred_after_switch']==0
    pending=assess(timer+[event('work_queue',8,work='hrtimer:pending')])
    assert pending['counts']['unfinished_selected_work']==1 and pending['coverage']=='open'
    rows.append(dict(case='operation-scoped-timer-completion',result='pass',detail='actual scoped expiry crosses the transition; cancelled generation and absence of an outer-pair owner remain distinct'))
    broken=[dict(r,task='reused-task') if r['kind']=='outer_exit' else r for r in records]
    assert assess(broken)['counts']['identity_mismatch']==1
    rows.append(dict(case='operation-task-identity-mismatch',result='pass',detail='a reused pid with a different task identity cannot close an operation'))
    bounded=records[:1]+[event('outer_enter',1,pid=99,**enter),event('window_begin',9)]+records[1:]+[event('window_end',51)]
    assert assess(bounded)['counts']['unknown_scope_entries']==0
    rows.append(dict(case='operation-window-excludes-staging',result='pass',detail='staging traffic remains raw but is excluded from the declared measured operation window'))
    parsed=list(trace_records(['nginx-12 [001] .... 1.000000001: __trace_printk: M10V1 event=outer_enter version=1 task=ab pid=12 tgid=12 object=cd\n']))
    assert parsed[0]['time_ns']==1_000_000_001 and parsed[0]['pid']==12 and parsed[0]['object']=='cd'
    import gzip
    from tempfile import TemporaryDirectory
    from verifier.tools.componentizer.effects.switch_records import read_records,trace_loss
    with TemporaryDirectory()as directory:
        root=Path(directory)
        texts=[[(1,'scope pid=12 scope=selected'),(2,'window_begin'),
                (3,'outer_enter version=1 task=ab pid=12 object=cd'),
                (5,'outer_exit version=1 task=ab pid=12 object=cd'),(6,'window_end')],
               [(4,'inner_enter version=1 task=ab pid=12 object=cd')]]
        for cpu,items in enumerate(texts):
            text=''.join(f'nginx-12 [{cpu:03d}] .... {clock}.000000001: tracing_mark_write: M10V1 event={message}\n'for clock,message in items)
            (root/f'witness.cpu{cpu}.trace.gz.gz').write_bytes(gzip.compress(gzip.compress(text.encode())))
            stats=root/f'cpu{cpu}';stats.mkdir()
            (stats/'stats.gz').write_bytes(gzip.compress(b'overrun: 0\ncommit overrun: 0\ndropped events: 0\n'))
        manifest=root/'witness.trace-parts.json.gz'
        manifest.write_bytes(gzip.compress(json.dumps(['witness.cpu0.trace.gz','witness.cpu1.trace.gz']).encode()))
        decoded=list(read_records([manifest]))
        assert assess(decoded,streamed=True)['counts']['paired_selected_operations']==1
        assert assess(decoded,streamed=True)['counts']==assess(decoded)['counts']
        assert trace_loss([root],2)['status']=='observed'
        probe=root/'probe.jsonl.gz.gz'
        probe.write_bytes(gzip.compress(gzip.compress(b'{"kind":"probe","time_ns":7}\n')))
        assert list(read_records([probe]))==[dict(kind='probe',time_ns=7)]
    rows.append(dict(case='operation-trace-task-clock-parser',result='pass',detail='integer trace clock and explicit task record preserve identity without floating clock conversion'))
    from importlib import import_module
    select=import_module('experiments.case5-verified-view.view').selection
    definition=dict(function='safe',match='exact',published_verified='1',published_tier='verified')
    accepted,excluded=select([definition,dict(definition,function='trusted',published_verified='0',published_tier='trusted'),
        dict(definition,function='unknown',published_verified='',published_tier='unknown'),dict(definition,function='absent',match='absent')])
    assert len(accepted)==1 and len(excluded)==3
    assert not select([definition,definition])[0]
    rows.append(dict(case='view-publication-definition-selection',result='pass',detail='only unique exact census acceptance enters the request; trusted/unknown/absent and duplicate names stay separate'))
    return rows


def bytecode_controls():
    import ctypes as C
    import struct
    from runtime.measure.census_load import Load
    from verifier.tools.componentizer.effects.bytecode import analyze, member, guards
    from verifier.tools.componentizer.effects.site_load import buffers
    rows = []

    def code(*insns):
        return b''.join(struct.pack('<BBhi', op, dst | src << 4, off, imm) for op, dst, src, off, imm in insns)

    read = (0x79, 0, 10, -8, 0)
    store = (0x7a, 10, 0, -8, 0)
    exit_ = (0x95, 0, 0, 0, 0)
    cases = [
        ('stack-unwritten-read', code(read, exit_), 'uninitialized'),
        ('stack-whole-write', code(store, read, exit_), 'initialized'),
        ('stack-partial-write', code((0x62, 10, 0, -8, 0), read, exit_), 'uninitialized'),
        ('stack-branch-missing-write', code((0x55, 1, 0, 1, 0), store, read, exit_), 'uninitialized'),
        ('stack-both-branches-write', code((0x15, 1, 0, 2, 0), store, (0x05, 0, 0, 1, 0), store, read, exit_), 'initialized'),
        ('stack-alias-write', code((0xbf, 2, 10, 0, 0), (0x07, 2, 0, 0, -8), (0x7a, 2, 0, 0, 0), read, exit_), 'initialized'),
        ('stack-loop-fixed-point', code(store, read, (0x55, 0, 0, -2, 0), exit_), 'initialized'),
        ('stack-atomic-read-before-write', code((0xdb, 10, 1, -8, 0), exit_), 'uninitialized'),
        ('stack-opaque-output', code((0xbf, 1, 10, 0, 0), (0x07, 1, 0, 0, -8), (0x85, 0, 0, 0, 1), read, exit_), 'open'),
    ]
    for name, raw, expected in cases:
        report = analyze(raw)
        assert report['reads'][-1]['status'] == expected, (name, report)
        rows.append(dict(case=name, result='pass', detail='byte initialization at CFG joins and aliases: ' + expected))
    out = analyze(cases[-1][1], call_writes={'opaque:1': [dict(argument=1, size=8)]})
    assert out['reads'][-1]['status'] == 'initialized'
    rows.append(dict(case='stack-explicit-output-contract', result='pass', detail='only declared unconditional output initializes escaped bytes'))
    types = {1: dict(kind=2, target=2), 2: dict(kind=4, name='node', target=8,
        fields=[dict(name='next', type=1, offset_bits=0, bitfield_size=0)])}
    assert member(types, 1, 0, 8)[0] == [('node', 'next', 0, 64)]
    assert member(types, 1, 4, 8) is None
    rows.append(dict(case='btf-recursive-pointer-field', result='pass', detail='pointer field is a leaf; crossing bounds is unresolved'))
    types.update({3: dict(kind=12, name='entry', target=4),
                  4: dict(kind=13, target=0, payload=struct.pack('<II', 0, 1))})
    guarded = analyze(code((0x15, 1, 0, 2, 0), (0x79, 0, 1, 0, 0), exit_, exit_))
    guard, complete = guards(guarded, 1, types, 'entry')
    assert complete and len(guard) == 1 and guard[0][-1] is False
    rows.append(dict(case='site-cfg-null-guard', result='pass', detail='fallthrough-only access retains its actual branch predicate'))
    raw = code(store, read, exit_)
    keep = C.create_string_buffer(raw)
    load = Load(insns=C.addressof(keep), insn_cnt=len(raw) // 8)
    before = bytes(keep)
    captured = buffers(load)
    assert bytes.fromhex(captured['insns']) == raw and bytes(keep) == before
    rows.append(dict(case='site-capture-observes-copied-buffers', result='pass', detail='exact numeric stream retained; input unchanged'))
    return rows


def receipt_controls(out):
    """Negative correspondence/receipt controls share the existing pytest item."""
    from verifier.tools.componentizer.effects.loader import PREMISES
    out.mkdir()
    p = dict(id="retained", producer_entries=[dict(program="entry", entry="entry")])
    (out / "capture.json").write_text(json.dumps(p))
    (out / "package.json").write_text(json.dumps(dict(captured_package="capture.json")))
    (out / "state.json").write_text(json.dumps(dict(retained_review=dict(config="evidence.json"))))
    transaction = dict(publication_error="0", restoration_error="0", linked_entries="1", restored_entries="1")
    verdict = dict(function="entry", status="verified", load_error="0")
    for name, row in (("transaction", transaction), ("verdict", verdict)):
        with (out / (name + ".csv")).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
    config = dict(correspondence="test package only", policy="unknown",
                  records=[dict(csv="transaction.csv", kind="entry_link", relation="same_package"),
                           dict(csv="verdict.csv", kind="normal_verdict", relation="same_package")],
                  missing_records={name: ["missing " + name] for name in PREMISES})
    rows = []

    def inspect(label, configuration):
        (out / "evidence.json").write_text(json.dumps(dict(versions=dict(retained=configuration))))
        report = evaluate(p, dict(retained_review=dict(config="evidence.json")), base=out)
        rows.append(dict(case=label, result="pass", detail="retained receipt correspondence and independent premises"))
        return report["obligations"]

    result = inspect("retained-verdict-independent-of-snapshot", config)
    assert result["availability"]["status"] == result["verified_policy"]["status"] == "discharged"
    assert result["rollback"]["status"] == result["operation_boundary"]["status"] == "open"
    assert result["rollback"]["parts"]["saved_inverse_binding"]["status"] == "discharged"
    parsed, _ = load_package(out / "package.json")
    assert parsed["producer_entries"] == p["producer_entries"]
    rows.append(dict(case="retained-producer-map-capture", result="pass", detail="consumed producer map reused without remote files"))
    c = deepcopy(config)
    c["records"][0].update(relation="related", correspondence="baseline, not candidate")
    result = inspect("retained-baseline-cannot-prove-candidate", c)
    assert result["availability"]["status"] == "open"
    c = deepcopy(config)
    c["records"][0]["where"] = dict(restored_entries="2")
    result = inspect("retained-empty-selection", c)
    assert all(v["status"] == "open" for v in result.values())
    c = deepcopy(config)
    c["records"][0]["csv"] = "absent.csv"
    result = inspect("retained-missing-receipt", c)
    assert all(v["status"] == "open" for v in result.values())
    with (out / "transaction.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(transaction))
        writer.writeheader()
        writer.writerow(dict(transaction, restoration_error="-1"))
    result = inspect("retained-failed-restoration", config)
    assert result["availability"]["status"] == "open"
    with (out / "transaction.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(transaction))
        writer.writeheader()
        writer.writerow(dict(transaction, linked_entries="2", restored_entries="2"))
    result = inspect("retained-entry-count-mismatch", config)
    assert result["availability"]["status"] == "open"
    with (out / "verdict.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(verdict))
        writer.writeheader()
        writer.writerow(dict(verdict, status="rejected", load_error="-13"))
    result = inspect("retained-rejection-unknown-scope", config)
    assert result["verified_policy"]["status"] == "open"
    assert result["verified_policy"]["parts"]["normal_code_verdict"]["status"] == "refuted"
    c = deepcopy(config)
    c["policy"] = "verified"
    result = inspect("retained-rejection-verified-scope", c)
    assert result["verified_policy"]["status"] == "refuted"
    batch = dict(binding_reports=[dict(name="one", package="package.json", state="state.json")])
    (out / "config.json").write_text(json.dumps(batch))
    command = [sys.executable, "-m", "verifier.tools.componentizer.effects.obligations", "--config",
               str(out / "config.json"), "--out", str(out / "batch")]
    execution = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    assert execution.returncode == 0, execution.stderr
    report = json.loads((out / "batch/run-0/report.json").read_text())
    assert report["versions"][0]["obligations"]["verified_policy"]["status"] == "refuted"
    rows.append(dict(case="retained-batch-report-only-cli", result="pass", detail="negative verdict exits zero; ten rows and parts retained"))
    return rows


def test_small_packages(tmp_path):
    controls(tmp_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--reader", type=Path)
    parser.add_argument("--checker", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    rows = controls(out, reader=args.reader, checker=args.checker)
    print(json.dumps(dict(host_controls=len(rows), result="pass", output=str(out))))


if __name__ == "__main__":
    main()
