"""Read retained evidence for obligations.py; historical reports, never admission.

A transaction receipt proves a transaction, not all four model histories.
Keep the individually supported premises even when the whole obligation is open.
Selections and package/cohort correspondence are explicit reviewed inputs.
"""
import csv
from collections import Counter, defaultdict, deque
import gzip
from importlib import import_module
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def retirement_run(run, out, sites):
    """Read a completed held-version run; never publish or retire anything."""
    from runtime.link.link_units import read
    from runtime.measure.native_trace import EVENT_LINE
    from verifier.tools.componentizer.effects.loader import escaped_addresses
    holder=import_module('experiments.usecases.component-composition.high-frequency-20261123.controller')
    run,out=Path(run),Path(out)
    guest=run/'guest'
    ledger=read(guest/'retained-version.json.gz')
    controller=read(guest/'segment-controller.json.gz')
    transaction=read(guest/'tx-1-1.json.gz')
    with Path(sites).open()as stream:
        package=holder.bind_retained_sites(dict(ledger),list(csv.DictReader(stream)),transaction)
    capture,=list((guest/'capture').glob('*/*/*/*/rollback/programs.json.gz'))
    programs=read(capture)
    map_ids={identity for program in ledger['programs']for identity in program.get('map_ids',[])}
    maps={row['id']:row for row in read(capture.parent/'maps.json.gz')if row['id']in map_ids}
    trace_stats={}
    for path in (capture.parent/'trace/per_cpu').glob('cpu*/stats.gz.gz'):
        text=gzip.decompress(gzip.decompress(path.read_bytes())).decode()
        trace_stats[path.parent.name]={key.strip():value.strip()for line in text.splitlines()
                                      if ':'in line for key,value in [line.split(':',1)]}
    state=dict(providers=[dict(id='bpf_prog:'+str(p['id']),program_id=p['id'],resident=True,observed=p)
                          for p in programs],held_program_refs=[],operation=dict(unlink_order=[]))
    fresh_fdinfo=0;fdinfo_errors=[]
    for ref in ledger['held_program_refs']:
        observed=dict(ref,kind='program_pid_inventory',
            evidence_file=str(capture),fd=None,
            observation='current kernel program/PID ownership; startup FD number is not a fresh observation')
        path=capture.parent/'fdinfo'/str(ref['holder_pid'])/(str(ref['fd'])+'.gz.gz')
        if path.exists():
            try:
                text=gzip.decompress(gzip.decompress(path.read_bytes())).decode()
                identity=next((int(line.split(':',1)[1])for line in text.splitlines()
                               if line.startswith('prog_id:')),None)
                if identity==ref['program_id']:
                    observed.update(kind='program_fd',fd=ref['fd'],fd_open=True,
                        fdinfo_program_id=identity,evidence_file=str(path),
                        observation='fresh rollback fdinfo and current program/PID inventory')
                    fresh_fdinfo+=1
                else:fdinfo_errors.append(dict(file=str(path),observed_program_id=identity,expected=ref['program_id']))
            except (OSError,EOFError,ValueError)as error:
                fdinfo_errors.append(dict(file=str(path),error=str(error)))
        state['held_program_refs'].append(observed)
    coverage,gaps=escaped_addresses(package,state)
    ready=read(guest/'callback-witness/ready.json.gz')
    done=read(guest/'callback-witness/done.json.gz')
    with gzip.open(guest/'callback-witness/writes.jsonl.gz','rt')as stream:
        writes=[json.loads(line)for line in stream]
    filters=read(capture.parent/'callback-trace.json.gz')if(capture.parent/'callback-trace.json.gz').exists()else None
    # Registration happens at live; final inventories are captured at rollback.
    live=capture.parent.parent/'live'
    filters=filters or read(live/'callback-trace.json.gz')
    callbacks=set(filters['callbacks'])
    exports=[]
    for path in (capture.parent/'jit').glob('*-functions.json.gz'):
        exports.extend(read(path).get('functions',[]))
    owners={row['program_id']for row in exports if row.get('address')in callbacks}
    resident={p['id']for p in programs if any(o.get('pid')==ledger['holder_pid']for o in p.get('pids',[]))}
    enabled={row['event']for row in filters['observations']if row.get('event')and row.get('error')is None}
    registration={'workqueue_queue_work','workqueue_execute_start','workqueue_execute_end'}<=enabled
    barrier=None;events=[];panic=False;unparsed_trace_lines=0
    with gzip.open(run/'guest-serial.log.gz','rt',errors='replace')as stream:
        for number,line in enumerate(stream,1):
            _,marker,barrier_text=line.partition('CS2_CALLBACK_POST_LOADER ')
            if marker:
                # /proc/uptime prints centiseconds. Use the end of that bin.
                # Independent console writers can prefix this protocol frame
                # with part of their JSON record; the literal frame survives.
                seconds,fraction=barrier_text.split()[0].split('.')
                barrier=int(seconds)*10**9+int(fraction.ljust(9,'0'))+10**7
            panic=panic or 'Kernel panic' in line or 'invalid opcode:' in line
            if line.startswith('CS2_UPGRADE_DONE'):break
            if ': workqueue_' not in line:continue
            found=EVENT_LINE.match(line)
            if found:
                row=found.groupdict()
                events.append(dict(row,monotonic_ns=int(row['seconds'])*10**9+
                    int(row['fraction'].ljust(9,'0')[:9]),pid=int(row['pid']),line=number))
            else:unparsed_trace_lines+=1
    events.sort(key=lambda row:(row['monotonic_ns'],row['line']))
    pending=defaultdict(deque);running=defaultdict(deque);completed=[];unmatched=Counter()
    for row in events:
        detail=row['detail']
        # Stock tracepoint formats are retained beside callback-trace.json.
        work=detail.split('work struct',1)[1].lstrip('= ').split()[0].rstrip(':')
        event=row['event']
        if event=='workqueue_queue_work':pending[work].append(row)
        elif event=='workqueue_execute_start':
            if pending[work]:running[work].append((pending[work].popleft(),row))
            else:unmatched['start_without_queue']+=1
        elif event=='workqueue_execute_end':
            if not running[work]:unmatched['end_without_start']+=1;continue
            queue,start=running[work].popleft()
            if barrier is None or queue['monotonic_ns']<barrier:continue
            linked=[w for w in writes if queue['pid']==ready['pid']and
                    w['begin_ns']<=queue['monotonic_ns']<=w['end_ns']]
            completed.append(dict(work=work,queue_pid=queue['pid'],queue_ns=queue['monotonic_ns'],
                start_ns=start['monotonic_ns'],end_ns=row['monotonic_ns'],
                queue_line=queue['line'],start_line=start['line'],end_line=row['line'],
                witness_write_matches=len(linked),inode=linked[0]['inode']if len(linked)==1 else None))
    summary=dict(research_questions=['RQ2','RQ4','RQ5'],run=str(run),version=ledger['version'],
        publication={key:transaction.get(key)for key in('returncode','loaded_programs','linked_entries',
            'restored_entries','linked_operations','restored_operations','publication_error','restoration_error')},
        segments=controller['segments'],transitions=len(controller['transitions']),
        holder_pid=ledger['holder_pid'],held_programs=len(ledger['programs']),
        current_holder_programs=len(resident),held_sites=sum(r['status']=='discharged'for r in coverage),
        fresh_holder_fdinfo_refs=fresh_fdinfo,holder_fdinfo_errors=fdinfo_errors,
        open_sites=sum(r['status']=='open'for r in coverage),retirement_gaps=gaps,
        bytes_jited=ledger['bytes_jited'],bytes_memlock=ledger['bytes_memlock'],
        holder_startup_rss_bytes=ledger['holder_rss_bytes'],
        referenced_maps=len(map_ids),resident_referenced_maps=len(maps),
        referenced_map_memlock_bytes=sum(row.get('bytes_memlock',0)for row in maps.values()),
        referenced_map_memlock_complete=map_ids==maps.keys()and all('bytes_memlock'in row for row in maps.values()),
        memory_boundary=ledger['memory_boundary'],callback_addresses=sorted(callbacks),
        callback_owner_programs=sorted(owners),callback_owners_still_held=bool(owners)and owners<=resident,
        workqueue_filters_enabled=registration,post_loader_barrier_upper_ns=barrier,
        paired_post_loader_callbacks=len(completed),
        witness_write_correlated_callbacks=sum(r['witness_write_matches']==1 for r in completed),
        source_writes=len(writes),witness_done_writes=done['writes'],unmatched_trace_events=dict(unmatched),
        unparsed_workqueue_lines=unparsed_trace_lines,
        unpaired_trace_queues=sum(map(len,pending.values())),unfinished_trace_executions=sum(map(len,running.values())),
        trace_cpu_statistics=trace_stats,
        trace_loss_counters={key:sum(int(row.get(key,'0'))for row in trace_stats.values())
                             for key in('overrun','commit overrun','dropped events')},
        panic_before_upgrade_done=panic,CC=0,LD=0,AR=0,report_only=True,
        limits=['Original full IR escape census and physical reclamation remain open.',
            'Current kernel PID ownership establishes a program reference, not the old FD number.',
            'Tracepoint filters bind callback addresses; displayed symbol aliases are not ownership.',
            'Constructor return probe failed; write correlation does not give an observed inode/work pointer join.',
            'Partial streamed trace is not complete callback/release coverage; repeated boots remain required.'])
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('escaped-addresses.csv',coverage),('post-loader-callbacks.csv',completed)]:
        with (out/name).open('w')as stream:
            fields=list(rows[0])if rows else ['work']
            writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
            writer.writerows({k:json.dumps(v)if isinstance(v,(list,dict))else v for k,v in row.items()}for row in rows)
    for name,value in [('retention-plan.json',package),('held-state.json',state),('summary.json',summary)]:
        (out/name).write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(summary))
    return summary


def records(spec, base):
    path = (base / spec["csv"]).resolve()
    with path.open(newline="") as stream:
        return [dict(row, evidence_file=str(path), evidence_line=str(line))
                for line, row in enumerate(csv.DictReader(stream), 2)
                if all(row.get(key) == str(value) for key, value in spec.get("where", {}).items())]


def part(status, reason, rows=()):
    return dict(status=status, reason=reason,
                evidence=[dict(file=r["evidence_file"], line=int(r["evidence_line"])) for r in rows])


def successful(row):
    return (row.get("publication_error") == "0" and row.get("restoration_error") == "0"
            and row.get("linked_entries", "").isdigit() and int(row["linked_entries"]) > 0
            and row.get("restored_entries") == row["linked_entries"])


def review(package, state, answer, base):
    """Refine only the selected historical package; no live freshness assertion."""
    request = state["retained_review"]
    config_path = (base / request["config"]).resolve()
    config = json.loads(config_path.read_text())["versions"][package["id"]]
    kinds, related, errors = {}, [], []
    for spec in config.get("records", []):
        try:
            rows = records(spec, config_path.parent)
            if not rows:
                errors.append(f"selection has no rows: {spec['csv']} {spec.get('where', {})}")
            if spec.get("relation") == "same_package":
                kinds.setdefault(spec["kind"], []).extend(rows)
            else:
                related.append(dict(kind=spec["kind"], correspondence=spec["correspondence"], rows=rows))
        except (OSError, ValueError, KeyError) as error:
            errors.append(str(error))
    obligations = answer["obligations"]
    for name, value in obligations.items():
        missing = config["missing_records"][name]
        value.update(status="open", reason="; ".join(missing + errors), missing_records=missing,
                     parts={}, assessment="retained package/cohort; no current publication authorization")
    scoped = kinds.get("scoped", [])
    global_ = kinds.get("entry_link", [])
    transactions = scoped + global_
    good = [r for r in transactions if successful(r)]
    entry_count = len(package.get("producer_entries", []))
    complete_entries = (entry_count > 0 and not package.get("package_diagnostics")
                        and not any(r.get("table_only") for r in package["producer_entries"])
                        and bool(good) and len(good) == len(transactions) and all(
                            int(r["linked_entries"]) == entry_count for r in good))
    # A declared package is the coverage domain. Unrelated image entries are
    # unchanged by the recorded binding transaction, under its Linux contract.
    if complete_entries and not errors:
        value = obligations["availability"]
        value.update(status="discharged", missing_records=[],
                     reason="every declared package entry published and restored with a loaded provider; "
                            "the binding protocol retains the previous runnable target until replacement; "
                            "conditional on the recorded kernel and a well-formed original image")
    for name in ("availability", "rollback"):
        obligations[name]["parts"]["publication_and_restoration"] = part(
            "discharged" if complete_entries else "open",
            "matching nonempty entry counts and zero publication/restoration errors" if complete_entries
            else "a matching completed package transaction is required", good)
    if scoped:
        # These are scoped kernel_rule transactions, not global text pokes.
        obligations["operation_boundary"]["parts"]["task_boundary_selection"] = part(
            "discharged" if complete_entries else "open",
            "successful cgroup rule transaction; recorded kernel rule_tasks_plt updates task binding "
            "at return to user mode and retains the previous task decision", good)
        obligations["rollback"]["parts"]["inverse_binding"] = part(
            "discharged" if complete_entries else "open",
            "kernel_rule detach removes this rule; original image binding remains the fallback; "
            "this path uses a retained decision, not an entry-link inverse journal", good)
    if global_:
        obligations["operation_boundary"]["parts"]["quiescent_text_publication"] = part(
            "discharged" if complete_entries else "open",
            "successful entry-link publication/restoration invokes the recorded kernel's "
            "stop_machine text-poke transaction with per-CPU instruction synchronization; "
            "logical-operation and queued-work quiescence are separate", good)
        obligations["rollback"]["parts"]["saved_inverse_binding"] = part(
            "discharged" if complete_entries else "open",
            "entry_prepare retains original locations/programs before entry_switch; successful detach "
            "applies the original slot; shared-state acceptance is separate", good)
    if good:
        for name in ("retirement", "unlink_order", "rollback"):
            obligations[name]["parts"]["provider_leases"] = part(
                "discharged", "recorded kernel holds program/generation references through link lifetime "
                "and keeps retired code through RCU/Tasks-RCU or the task binding release; "
                "escaping callbacks and complete dependency order remain separate", good)
    # A code verdict needs no global provider/work inventory. The requested
    # policy is an explicit input; a trusted-path label is never a proof.
    verdicts = kinds.get("normal_verdict", [])
    policy = config.get("policy")
    if verdicts and not errors:
        entries = {r["program"] for r in package.get("producer_entries", [])}
        covered = {r.get("function") for r in verdicts}
        if entries and entries <= covered:
            rejected = [r for r in verdicts if r.get("status") == "rejected"
                        and r.get("load_error", "").lstrip("-").isdigit() and int(r["load_error"]) < 0]
            accepted = all(r.get("status") == "verified" and r.get("load_error") == "0" for r in verdicts)
            if accepted or (rejected and policy == "verified"):
                obligations["verified_policy"].update(
                    status="refuted" if rejected else "discharged", missing_records=[],
                    reason="normal verifier rejects an entry required by the verified-scope contract" if rejected
                    else "normal verifier accepted every packaged entry, satisfying the code-verdict condition "
                         "for any scope that requests verified code; "
                         "trusted execution and functional/shared-state safety are separate")
            elif rejected:
                obligations["verified_policy"]["reason"] += (
                    "; normal code verdict is rejected; an actual verified-only scope policy is required "
                    "to refute the whole scope/verifier condition")
            obligations["verified_policy"]["parts"]["normal_code_verdict"] = part(
                "refuted" if rejected else "discharged" if accepted else "open",
                "executed normal BPF_PROG_LOAD records, independently of trusted publication labels", verdicts)
    elif policy == "trusted" and complete_entries and not errors:
        obligations["verified_policy"].update(status="discharged", missing_records=[],
            reason="recorded publication uses the publisher's default trusted-permitted scope; "
                   "the verified-code condition is vacuous for this request")
    reclaims = kinds.get("reclamation", [])
    if reclaims:
        obligations["retirement"]["parts"]["delayed_program_lookup"] = part(
            "discharged", "retained ID lookups record presence/ENOENT after the specified wait; "
            "neither result inventories all running frames or escaped callbacks", reclaims)
    for value in obligations.values():
        value["mechanism_basis"] = config.get("mechanism_basis", [])
        value["correspondence"] = config["correspondence"]
    answer.update(related_evidence=related, evidence_errors=errors,
                  scope_of_assessment=config["correspondence"], current_state_validated=False)
    return answer


def batch(config, base, out, workers=None):
    """Batch the existing two-input command over independent retained packages."""
    from verifier.tools.componentizer.effects.loader import run

    def one(item):
        return run(base / item["package"], base / item["state"], out=out / item["name"])

    with ThreadPoolExecutor(max_workers=workers or os.cpu_count() or 1) as pool:
        answers = list(pool.map(one, config["binding_reports"]))
    versions = [version for answer in answers for version in answer["versions"]]
    rows, summaries, parts = [], [], []
    for version in versions:
        counts = {key: 0 for key in ("discharged", "open", "refuted")}
        for name, value in version["obligations"].items():
            counts[value["status"]] += 1
            rows.append(dict(version=version["id"], obligation=name, status=value["status"], reason=value["reason"],
                             premises=";".join(value["premises"]),
                             missing_records=";".join(value.get("missing_records", [value["reason"]]))))
            for premise, evidence in value.get("parts", {}).items():
                parts.append(dict(version=version["id"], obligation=name, part=premise,
                                  status=evidence["status"], reason=evidence["reason"],
                                  evidence=json.dumps(evidence["evidence"])))
        summaries.append(dict(version=version["id"], **counts))
    for filename, table in (("results.csv", rows), ("version-summary.csv", summaries), ("parts.csv", parts)):
        if not table:
            continue
        with (out / filename).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)
    return dict(report_only=True, versions=versions, boundary="Retained evidence review; no live authorization")
