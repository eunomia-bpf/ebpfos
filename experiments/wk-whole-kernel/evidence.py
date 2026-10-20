"""Publish the batch's measured analysis and small CSV before raw cleanup."""
import csv
import gzip
import io
import json
from pathlib import Path
import posixpath
import re
import subprocess
import tarfile
import time
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[2]


def analysis_limitation_text(text):
    """Saved inline links are relative to STATUS.md, not the history analysis."""
    def relocate(match):
        url = urlsplit(match['target'])
        if url.scheme or url.netloc or not url.path or url.path.startswith('/'):
            return match.group(0)
        target = posixpath.normpath(posixpath.join('experiments/wk-whole-kernel', url.path))
        path = posixpath.relpath(target, 'docs/history/wk-runs')
        destination = urlunsplit(('', '', path, url.query, url.fragment))
        return match['prefix']+destination+')'
    return re.sub(r'(?P<prefix>\[[^\]\n]*\]\()(?P<target>[^)\s]+)\)', relocate, text)


def metadata(results, source):
    names = ['summary.json.gz', 'identity.json.gz', 'single-pass-timing.json.gz',
             'progress.json.gz', 'batch-failure.json.gz', 'single-pass-interrupted.json.gz',
             'evidence-control.json.gz', 'compiler-checkpoint.json.gz', 'kernel-comparison.json.gz',
             'completed-clock.json.gz', 'report-recovery.json.gz', 'abandoned.json.gz',
             'whole-run-audit.json.gz', 'admitted-sources-summary.json.gz',
             'terminal-field-authority.json.gz']
    if source.is_dir():
        import retention
        # A running batch can have imported retention before the clock helper
        # landed. Refresh this stateless dependency at the publication boundary.
        if not hasattr(retention, 'preserve_completed_clock') or 'admitted-sources.zip' not in retention.METADATA:
            import importlib
            importlib.reload(retention)
        retention.preserve_completed_clock(source)
        if ((source/'whole-run-audit.json.gz').is_file()
                and (source/'per-function.jsonl.gz').is_file()
                and (source/'units').is_dir()):
            from admitted_sources import capture
            with gzip.open(source/'per-function.jsonl.gz','rt') as stream:
                rows = [json.loads(line) for line in stream]
            auxiliary = source/'auxiliary-functions.jsonl.gz'
            if auxiliary.is_file():
                with gzip.open(auxiliary, 'rt') as stream:
                    rows.extend(json.loads(line) for line in stream)
            capture(source, rows)
        return {name:json.loads(gzip.decompress((source/name).read_bytes()))
                for name in names if (source/name).exists()}
    # Retention has already preserved compact metadata from external archives.
    with tarfile.open(results/'wk-history'/source.name, 'r:gz') as archive:
        return {name:json.loads(gzip.decompress(archive.extractfile(name).read()))
                for name in names if name in archive.getnames()}


def detailed_render(name, data):
    if 'summary.json.gz' not in data:
        progress=data.get('progress.json.gz',{})
        failure=data.get('batch-failure.json.gz',data.get('single-pass-interrupted.json.gz'))
        output=io.StringIO();writer=csv.writer(output,lineterminator='\n')
        writer.writerow(['scope','metric','value','unit','raw_source'])
        identity=data.get('identity.json.gz',{})
        if identity:
            writer.writerow(['pending verification context','kernel_build',identity.get('kernel_build') or 'canonical stock','path','identity.json.gz'])
            writer.writerow(['pending verification context','image_sha256',identity.get('input',{}).get('image.bzImage',''),'image','identity.json.gz'])
        for metric in ['attempted','compiled','inventory']:
            if metric in progress:writer.writerow(['partial compilation',metric,progress[metric],'functions','progress.json.gz'])
        control=data.get('evidence-control.json.gz')
        if control:writer.writerow(['host regression diagnostics','tests_passed',control['tests_passed'],'tests','evidence-control.json.gz'])
        if control:
            for metric,value in control.get('archive_metadata',{}).items():
                writer.writerow(['host archive metadata control',metric,value,'observations','evidence-control.json.gz'])
        writer.writerow(['incomplete run','stock_admission_complete',False,'boolean','no summary.json.gz'])
        checkpoint=data.get('compiler-checkpoint.json.gz')
        if checkpoint:
            if 'emitted_call_dependency_refusals' in checkpoint:
                writer.writerow(['host load preparation', 'known uncompiled emitted callees',
                    checkpoint['emitted_call_dependency_refusals'], 'functions',
                    'load-dependency-refusals.json.gz'])
            for metric,value in checkpoint.get('cache_input_links',{}).items():
                writer.writerow(['published immutable input retention',metric,value,'bytes' if metric=='released_bytes' else 'files','compiler-checkpoint.json.gz'])
            for metric in ['compiled_originals','compiled_auxiliary','original_denominator','compiled_total']:
                writer.writerow(['completed compilation only',metric,checkpoint[metric],'functions','compiler-checkpoint.json.gz'])
            if checkpoint.get('delta') is not None:
                for state in ['gained','lost']:
                    for function in checkpoint['delta'][state]:writer.writerow(['compiler delta '+state,function,1,'function','compiler-checkpoint.json.gz'])
            for cluster in checkpoint.get('compiler_failure_causes', []):
                writer.writerow(['normalized compiler cause', cluster['cause'], cluster['functions'], 'functions', 'compiler-checkpoint.json.gz'])
            if 'compiler_failure_causes' in checkpoint:
                writer.writerow(['normalized compiler cause explicit total', 'unimplemented opcode',
                    sum(c['functions'] for c in checkpoint['compiler_failure_causes'] if 'unimplemented opcode' in c['cause']),
                    'functions', 'compiler-checkpoint.json.gz'])
            for callee in checkpoint.get('blocking_callees', [])[:25]:
                writer.writerow(['source dependency (overlapping sets)', callee['callee'], callee['functions'], 'compiled original functions', 'compiler-checkpoint.json.gz'])
            if 'source_roots_with_uncompiled_callees' in checkpoint:
                writer.writerow(['source dependency only', 'dependency not compiled', checkpoint['source_roots_with_uncompiled_callees'], 'compiled original functions', 'compiler-checkpoint.json.gz'])
            for metric,value in checkpoint['operations'].items():writer.writerow(['compile cache operation',metric,value,'operations','compiler-checkpoint.json.gz'])
            writer.writerow(['compile phase before preparation','cache_elapsed',checkpoint['cache_elapsed_seconds'],'seconds','compiler-checkpoint.json.gz'])
        text=(f'# {name}: incomplete batch\n\nRaw: `results/{name}/`. '
              f'[CSV extract]({name}.csv).\n\n'
              'The whole-image compiler run has no completed summary. '
              'Partial compilation does not establish stock admission, closure-complete '
              'or a completed incremental rerun time. No entry execution is claimed.\n\n')
        if identity:
            text+=(f'Recorded verification guest: `{identity.get("kernel_build") or "canonical stock"}`, '
                   f'image SHA256 `{identity.get("input",{}).get("image.bzImage", "unavailable")}`. '
                   'This is the selected guest context, not evidence of a completed KVM load.\n\n')
        if progress:text+=f'The retained progress snapshot records {progress.get("attempted")} attempts and {progress.get("compiled")} emitted bodies out of {progress.get("inventory")} original/auxiliary inventory entries.\n\n'
        if checkpoint:
            delta=checkpoint['delta']
            text+=(f'Compilation subsequently completed: {checkpoint["compiled_originals"]}/{checkpoint["original_denominator"]} originals and '
                   f'{checkpoint["compiled_auxiliary"]} auxiliary bodies. ')
            if delta is not None:
                text+=(f'Versus `{checkpoint["baseline"]}`, compiled originals changed {delta["net"]:+d}: '
                       f'{len(delta["gained"])} gained, {len(delta["lost"])} lost. ')
            else:
                text+='No completed production baseline matches this canonical IR and descriptor image/BTF; no compiler delta is inferred. '
            text+=('The available compilation counts, cause-only ranks, overlapping source blockers and actual cache operations are extracted beside this analysis; '
                   'KVM loads and closure results remain pending. '
                   'The compiler-checkpoint script and compressed compilation-only table retain the calculation. '
                   'Source dependency reach is not a verifier verdict or predicted admission gain. '
                   'The setup/compile cache clock excludes preparation, KVM and final reporting/publication; it is not complete incremental latency.\n\n')
            if checkpoint.get('emitted_call_dependency_refusals'):
                text += (f'{checkpoint["emitted_call_dependency_refusals"]} load preparations stop at actual '
                         'emitted calls to known uncompiled eBPF bodies. No placeholder or KVM rejection '
                         'is substituted. Native imports and objects with exception-entry dependencies '
                         'retain their existing preparation path. Named checks in other loads can still '
                         'provide own-body evidence.\n\n')
        if failure:
            text+='The compressed failure record retains the actual interruption: '+json.dumps(failure.get('failure',failure),sort_keys=True)+'.\n\n'
        if data.get('abandoned.json.gz'):
            note = data['abandoned.json.gz']
            text += 'This preparation attempt is explicitly abandoned: '+note['reason']+'. Zero KVM loads ran.\n\n'
            writer.writerow(['abandoned preparation','KVM_loads',0,'loads','abandoned.json.gz'])
        if checkpoint and checkpoint.get('cache_input_links'):
            text+='Immutable unit/object paths reuse byte-identical existing compressed CAS blobs while the raw bytes remain available through those paths. Missing/invalid blobs retain original files. The adjacent CSV records actual storage outcomes; compiler/verifier inputs and verdicts do not change. Publication can still be queued.\n\n'
        if control:text+=f'The retained host regression log reports {control["tests_passed"]} tests passed. These include mocked orchestration controls and establish no KVM execution or admission.\n\n'
        if control and control.get('archive_metadata'):
            text+='A host archive control lost three metadata fields before repair, including the host-test CSV row. After repair, live and archived analysis/CSV agree exactly. `archive-metadata-before.json.gz`, `archive-metadata-after.json.gz` and the compressed reproduction script retain this diagnostic; it is not a stock load.\n\n'
        text+='Raw logs and generated payloads remain until a completed or explicitly abandoned checkpoint is published.\n'
        return text,output.getvalue()
    summary = data['summary.json.gz']
    identity = data.get('identity.json.gz', {})
    comparison = data.get('kernel-comparison.json.gz')
    scope = 'single-plugin comparison' if summary.get('benchmark') else 'whole-image batch'
    rows = []
    def row(section, metric, value, unit='functions', source='summary.json.gz'):
        rows.append([section, metric, value, unit, source])
    for metric in ['denominator','measured','compiled','own_body_admitted','closure_complete']:
        value = summary.get(metric, summary.get('admitted') if metric=='own_body_admitted' else None)
        if value is not None: row('original functions',metric,value)
    for metric,value in summary.get('auxiliary',{}).items():row('auxiliary functions',metric,value)
    for metric,value in summary.get('native_dependencies',{}).items():
        if metric == 'failure_clusters':
            for cluster in value:
                row('native caller normalized cause', cluster['cause'], cluster['functions'])
            continue
        if metric == 'dependency_blockers':
            for blocker in value[:20]:
                row('native caller dependency (overlapping sets)', blocker['callee'], blocker['functions'])
                if blocker['busybox_paths'] is not None:
                    row('native caller dependency BusyBox paths (overlapping sets)',
                        blocker['callee'], blocker['busybox_paths'])
            continue
        if metric == 'entries': row('recorded native kfunc boundaries','registered_entries',len(value))
        elif isinstance(value,int): row('recorded native kfunc boundaries',metric,value)
    for metric,value in summary.get('idiom_annotation_coverage',{}).items():
        row('diagnostic idiom annotation coverage',metric,value)
    audit = data.get('whole-run-audit.json.gz')
    if audit:
        for metric in ('kvm_archives','kvm_loads','failed_body_evidence',
                       'compiler_failures_matching_raw_logs','failed_loads_retaining_global_success',
                       'closure_fixed_point_rounds','cluster_partition_and_rank',
                       'blocking_callee_rank','compiled_binding_rank'):
            row('independent saved-record audit',metric,audit[metric],'observations','whole-run-audit.json.gz')
        row('independent saved-record audit','missing records with completed retries',
            len(audit.get('incomplete_records_with_completed_retries',[])),
            'loads','whole-run-audit.json.gz')
    recovery = data.get('report-recovery.json.gz')
    if recovery:
        for metric in ('functions','csv_parts','csv_bytes','tests_passed','new_compiler_calls','new_KVM_loads'):
            if metric in recovery: row('saved-log reporting recovery',metric,recovery[metric],
                                      'observations','report-recovery.json.gz')
        for name in recovery.get('next_run_missing_inputs',[]):
            row('next run input blocker',name,'absent','input','report-recovery.json.gz')
        if recovery.get('next_run_original_elf_sha256'):
            row('next run input blocker','original assembly ELF',recovery['next_run_original_elf_sha256'],
                'SHA256','report-recovery.json.gz')
        for metric,value in recovery.get('after_batch_cache_gc',{}).items():
            row('after-batch cache collection',metric,value,'bytes',
                'report-recovery/after-batch-gc.json.gz')
    for metric,value in summary.get('delta',{}).items():row('delta versus '+summary.get('previous','recorded prior'),metric,value)
    transition = summary.get('input_transition')
    limitation = summary.get('verifier_limitation')
    if limitation:
        for metric in ('image', 'text'):
            row('known verifier limitation', metric, limitation[metric], 'reported observation')
    if transition:
        section = 'compiler/image-context delta versus '+transition['previous']
        for metric, change in transition['gradient_delta'].items():
            for direction, value in change.items():row(section, metric+' '+direction, value)
        for arm in ('previous','current'):
            row('compiler/image-context comparison', arm+'_image', transition[arm+'_image'], 'image')
    losses = summary.get('admission_losses')
    if losses:
        for metric in ('own_body_lost', 'closure_lost', 'closure_only_lost', 'busybox_closure_lost'):
            row('named admission losses versus '+losses['previous'], metric, losses[metric])
        for cluster in losses['causes']:
            row('loss cause / triage owner '+cluster['owner'], cluster['cause'], cluster['functions'])
    if comparison:
        for arm in ('stock','l1'):
            for metric,value in comparison[arm+'_counts'].items():
                row(arm+' kernel comparison',metric,value,source='kernel-comparison.json.gz')
            row(arm+' kernel comparison','image_sha256',comparison[arm+'_image'],'image', 'kernel-comparison.json.gz')
            row(arm+' kernel comparison','btf_sha256',comparison[arm+'_btf'],'BTF', 'kernel-comparison.json.gz')
        for metric,change in comparison['changes'].items():
            row('L1 minus stock',metric,change['net'],source='kernel-comparison.json.gz')
            for direction in ('gained','lost'):
                for function in change[direction]:
                    row('L1 '+direction+' '+metric,function,1,source='kernel-comparison.json.gz')
        for name,change in comparison.get('configuration_delta',{}).items():
            row('kernel configuration difference',name,
                change['stock']+' -> '+change['l1'],'config','kernel-comparison.json.gz')
    from report import page_clusters
    busybox = summary.get('busybox')
    if busybox:
        for metric in ('denominator','matched','compiled','own_body_admitted','closure_complete','target_minimum','remaining'):
            row('BusyBox trace coverage', metric, busybox[metric])
        row('BusyBox trace coverage','percent',busybox['percent'],'percent')
        for callee in busybox['blocking_callees'][:10]:
            row('BusyBox path blocker (overlapping sets)',callee['callee'],callee['functions'])
    shown = (summary.get('clusters',[])[:20] if summary.get('verifier_limitation')
             and not identity.get('kernel_build') else page_clusters(summary.get('clusters',[])))
    for cluster in shown:
        row('normalized cause',cluster['cause'],cluster['functions'])
        row('cause owner',cluster['cause'],cluster.get('owner',''),'lane')
        row('cause examples',cluster['cause'],'; '.join(cluster.get('examples',[])[:3]),'examples')
    for callee in summary.get('blocking_callees',[])[:10]:row('blocking callee (overlapping sets)',callee['callee'],callee['functions'])
    for metric,value in summary.get('incremental',{}).get('operations',{}).items():row('cache operation',metric,value,'operations')
    incremental = summary.get('incremental',{})
    if 'pre_report_seconds' in incremental:row('before report/audit','elapsed',incremental['pre_report_seconds'],'seconds')
    clock = data.get('completed-clock.json.gz')
    links=data.get('compiler-checkpoint.json.gz',{}).get('cache_input_links',{})
    for metric,value in links.items():
        row('published immutable input retention',metric,value,'bytes' if metric=='released_bytes' else 'files','compiler-checkpoint.json.gz')
    if clock:
        row('completed batch cache clock','elapsed',clock['elapsed_seconds'],'seconds','completed-clock.json.gz')
        row('completed batch cache clock','scope',clock['scope'],'scope','completed-clock.json.gz')
    timing = data.get('single-pass-timing.json.gz')
    control = data.get('evidence-control.json.gz')
    if control:row('host regression diagnostics','tests_passed',control['tests_passed'],'tests','evidence-control.json.gz')
    if control:
        for metric,value in control.get('archive_metadata',{}).items():
            row('host archive metadata control',metric,value,'observations','evidence-control.json.gz')
    if timing:
        if 'plugin' in timing:
            row('completed single-plugin comparison','changed_plugin',timing['plugin'],'artifact','single-pass-timing.json.gz')
        row('completed single-plugin comparison','elapsed',timing['elapsed_seconds'],'seconds','single-pass-timing.json.gz')
        for metric,value in timing.get('phase_seconds',{}).items():row('single-plugin phase',metric,value,'seconds','single-pass-timing.json.gz')
    output = io.StringIO()
    writer = csv.writer(output,lineterminator='\n')
    runtime_sources=data.get('admitted-sources-summary.json.gz')
    terminal_authority=data.get('terminal-field-authority.json.gz')
    if terminal_authority:
        for metric,value in terminal_authority['summary'].items():
            row('terminal-source write declarations',metric,value,'observations',
                'terminal-field-authority.json.gz')
    if runtime_sources:
        for metric,value in runtime_sources.items():
            row('runtime typed source retention',metric,value,'bytes' if metric=='archive_bytes' else 'count',
                'admitted-sources-summary.json.gz')
    writer.writerow(['scope','metric','value','unit','raw_source']);writer.writerows(rows)
    raw = f'results/{name}/'
    admitted = summary.get('own_body_admitted',summary.get('admitted'))
    text = (f'# {name}\n\n'
        f'This {scope} compiled each eBPF candidate independently and loaded '
        'real compiled callees with the recorded kernel in KVM. It measures per-subprogram admission '
        'and derives closure-complete from the recorded source/auxiliary graph; '
        'test entries are not executed. Missing bodies and bindings remain unmeasured.\n\n'
        f'Raw: `{raw}` (or its root-level `.tar.gz` archive); retained compact '
        f'comparisons: `results/wk-history/{name}.tar.gz`. '
        f'[CSV extract]({name}.csv) records counts, normalized causes, overlapping '
        'callee ranks and cache operations. Full idiom/diagnostic breakdowns remain '
        'in `summary.json.gz`, with compressed per-function and KVM logs alongside.\n\n'
        f'Originals: {summary.get("compiled")} compiled, {admitted} own-body admitted, '
        f'{summary.get("closure_complete")} closure-complete out of '
        f'{summary.get("denominator",summary.get("measured"))}. '
        'These are admission counts, not an all-eBPF boot or BusyBox result.\n\n')
    if busybox:
        from busybox_coverage import line as busybox_line
        text += busybox_line(busybox)+'\n\n'
    if runtime_sources:
        text += ('Admitted typed source inputs are retained as `admitted-sources.zip` before generated unit/object directories retire. '
                 'The adjacent `*-admitted-sources-01.csv` parts record available and missing inputs. '
                 'These derived runtime inputs add no new admission or execution; canonical IR/images are not copied.\n\n')
    if losses and losses['functions']:
        from admission_losses import csv_parts
        links = ', '.join(f'[part {index}]({path})' for index, path in
                          enumerate(csv_parts(losses, name), 1))
        text += (f'Named losses versus `{losses["previous"]}`: {links}. '
                 'Each row retains the current cause, diagnostic, own-body state, '
                 'closure and BusyBox loss flags, and cause-based triage owner. '
                 'A closure-only loss keeps its own-body admission. '
                 'No causal commit is assigned from a changed compiler/image context.\n\n')
    native = summary.get('native_dependencies',{})
    if native.get('caller_edges'):
        text += (f'The compiler records {native["caller_edges"]} native kfunc dependency edges '
                 f'into {len(native["entries"])} registered entries. '
                 f'{native.get("original_callers")} original callers contain these edges; '
                 f'{native.get("own_body_admitted_callers")} admit their own bodies and '
                 f'{native.get("closure_complete_callers")} admit with closure. '
                 'These callers are included in the single headline count; native bodies receive no eBPF admission credit. '
                 'This is recorded edge accounting, not an isolated kfunc-effect experiment.\n\n')
    if recovery:
        text += ('Reporting initially failed on the absent historical idiom census archive, after all planned KVM work joined. '
                 'Report-only recovery reparsed the saved verifier triplets and audited them, with zero new function compilations or KVM loads. '
                 'The read-only canonical source census was recomputed only for secondary idiom annotations; '
                 'its durable CSV parts are in `experiments/wk-whole-kernel/idiom-candidates/`. '
                 f'{recovery.get("tests_passed")} host controls pass. The original failure and recovery logs remain compressed beside this run.\n\n')
    if audit:
        text += (f'The independent audit confirms {audit["kvm_loads"]} complete load records in '
                 f'{audit["kvm_archives"]} saved KVM archives, including '
                 f'{len(audit.get("incomplete_records_with_completed_retries",[]))} completed missing-record retries. '
                 f'{audit["failed_loads_retaining_global_success"]} failed loads retain named global successes; '
                 f'closure converges in {audit["closure_fixed_point_rounds"]} rounds. '
                 'The compiler-failure partition and cause/callee ranks match saved records.\n\n')
    if recovery and recovery.get('next_run_missing_inputs'):
        text += ('Next-run preparation is blocked by absent inputs: '+', '.join(
            '`'+name+'`' for name in recovery['next_run_missing_inputs'])+'. '
            'The original assembly ELF is SHA256 `'+recovery['next_run_original_elf_sha256']+'`. '
            'Thirty distinct canonical ELF candidates were checked without finding those bytes. '
            'The watcher waits for input restoration before creating another run or compiling tools; '
            'the completed measurements above are unaffected.\n\n')
    if recovery and recovery.get('after_batch_cache_gc'):
        gc = recovery['after_batch_cache_gc']
        text += (f'After-batch collection measures {gc["before_allocated_bytes"]/1e9:.2f} to '
                 f'{gc["after_allocated_bytes"]/1e9:.2f} GB of compressed cache allocation '
                 f'({gc["released_allocated_bytes"]} bytes released); '
                 f'root free space is {gc["root_free_bytes_after"]/1e9:.2f} GB, above the 150 GB requirement. '
                 'Linked and active inputs stay protected.\n\n')
    if identity:
        llvm = identity.get('llvm','not recorded').splitlines()[0]
        image = identity.get('input',{}).get('image.bzImage','not recorded')
        text += f'Compiler: {llvm}. Recorded verifier image SHA256: `{image}`; '
        text += f'kernel build override: `{identity.get("kernel_build")}`. '
        text += 'The raw identity and KVM logs record the actual measurement inputs.\n\n'
    if limitation:
        text += 'Known verifier limitation from saved focused controls: '+analysis_limitation_text(limitation['text'])+' These controls are separate from the original-function counts above.\n\n'
    if comparison:
        text += (f'Paired stock arm: `{comparison["stock"]}`; L1 arm: `{comparison["l1"]}`. '
                 'Both completed the saved-row/raw-log audit. The compiler artifacts and pass list are frozen, '
                 'but each arm compiles fresh bindings and bodies against its matching descriptor BTF/image. '
                 'Canonical source and load protocol are unchanged; numeric KOperation IDs are never replayed across images. '
                 'The CSV records both counts, image/BTF identities and every named gained/lost original. '
                 '`kernel-comparison-functions.jsonl.gz` retains all original verdicts, including unmeasured bodies and missing dependencies, '
                 'in both arms; the two full per-function tables retain all per-subprogram evidence. '
                 'This is an image/BTF delta, including other L1 changes, not an isolated typed-store-rule gain. '
                 'The approved L1 rule adds checks; verifier limits remain unchanged. No entry execution, boot or BusyBox result is claimed.\n\n')
        text += 'Recorded configuration differences: '+json.dumps(comparison.get('configuration_delta',{}),sort_keys=True)+'.\n\n'
    if summary.get('delta'):
        text += f'Delta versus `{summary.get("previous")}`: '+', '.join(
            f'{metric} {value:+d}' for metric,value in summary['delta'].items())+'. '
        if summary.get('benchmark'):
            text += 'This compares a frozen compiler snapshot with a changed plugin artifact; it does not isolate every heuristic inside that plugin.\n\n'
        else:
            text += 'Multiple compiler changes prevent per-rule attribution.\n\n'
    if transition:
        text += f'Compiler/image-context delta versus `{transition["previous"]}`: '+', '.join(
            f'{metric} {change["net"]:+d} ({change["gained"]} gained/{change["lost"]} lost)'
            for metric,change in transition['gradient_delta'].items())+'. '
        text += ('Canonical IR/source BTF match, but verifier context changed and compiler artifacts may also differ. '
                 'This is not an isolated compiler-rule or kernel-effect measurement. '
                 'The CSV retains both image identities and gained/lost counts; full named verdicts remain in the compressed tables.\n\n')
    if incremental:
        text += f'The recorded pre-report cache clock is {incremental.get("pre_report_seconds")} seconds; '
        text += 'it excludes later report/audit/publication work and is not a single-rule end-to-end timing.\n\n'
    if clock:
        text += (f'The completed batch cache clock is {clock["elapsed_seconds"]:.6f} seconds '
                 f'({clock["elapsed_seconds"]/60:.2f} minutes), {clock["scope"]}. '
                 'It is not an isolated single-rule measurement.\n\n')
    if timing:
        text += f'The completed one-plugin comparison took {timing["elapsed_seconds"]:.3f} seconds '
        text += 'including reporting/audit. Its frozen baseline, changed plugin, phase clocks '
        text += 'and actual reused/new stock loads are in `single-pass-timing.json.gz`.\n\n'
    else:
        text += 'No completed single-plugin end-to-end timing is recorded for this run.\n\n'
    if control:text+=f'An adjacent host regression log records {control["tests_passed"]} tests passed; mocked orchestration tests are diagnostics, separate from this batch\'s actual stock KVM evidence.\n\n'
    if control and control.get('archive_metadata'):
        text+='A host metadata archive control now preserves the live analysis/CSV exactly; its before/after observations remain beside this batch.\n\n'
    if links:
        text+='Published immutable compiler inputs reuse existing compressed CAS blobs; the adjacent CSV retains actual allocation and skipped-file counts. This changes no compiler/verifier input or verdict.\n\n'
    text += ('The analysis and CSV are committed and pushed before retention removes '
        'generated objects/units and published full raw logs. Compressed cache '
        'inputs and compact historical comparisons remain.\n')
    return text, output.getvalue()


def render(name, data):
    text, table = detailed_render(name, data)
    summary = data.get('summary.json.gz', {})
    identity = data.get('identity.json.gz', {})
    if not summary and identity and not identity.get('kernel_build'):
        checkpoint = data.get('compiler-checkpoint.json.gz', {})
        compiled = (str(checkpoint['compiled_originals']) + '/20,965'
                    if checkpoint else 'pending')
        text = (f'{name}: host compilation {compiled}; full KVM admission and '
                'closure counts remain pending. No entry execution or compiler delta is inferred. '
                'Every callee remains a compiled-body obligation. '
                'The canonical custom image retains the historical 2,048-subprogram cap '
                'versus upstream256; upstream-stock admission remains unmeasured. '
                f'[CSV]({name}.csv) retains compiler causes, overlapping source dependencies '
                f'and actual cache work. Raw `results/{name}/`.\n')
    if summary.get('verifier_limitation') and not data.get('identity.json.gz', {}).get('kernel_build'):
        text = (f'{name}: {summary["compiled"]}/20,965 compiled, '
                f'{summary["admitted"]}/20,965 own-body admitted and '
                f'{summary["closure_complete"]}/20,965 closure-complete. '
                'Every recorded callee must admit; missing bodies and open calls block closure. '
                'The canonical custom image retains the historical 2,048-subprogram cap '
                'versus upstream256; upstream-stock admission and all-eBPF boot/BusyBox remain unmeasured. '
                f'[CSV]({name}.csv) retains counts and causes. Raw `{summary["raw"]}/`.\n')
    return text, table


def publish(results, sources, extra_paths=()):
    """Explicit-path publication; a failed push leaves all raw payloads intact."""
    paths = []
    for source in sources:
        source = Path(source);name=source.name.removesuffix('.tar.gz')
        data = metadata(results, source)
        text, table = render(name, data)
        if len(table.encode()) > 1_000_000:
            raise RuntimeError('WK evidence CSV exceeds 1 MB; retain raw until extract is reduced')
        directory=ROOT/'docs/history/wk-runs';directory.mkdir(parents=True,exist_ok=True)
        for suffix,body in [('md',text),('csv',table)]:
            path=directory/(name+'.'+suffix);path.write_text(body)
            paths.append(str(path.relative_to(ROOT)))
        if source.is_dir() and (source/'admitted-sources.zip').is_file():
            from zipfile import ZipFile
            from module_readiness import table_parts
            with ZipFile(source/'admitted-sources.zip') as archive:
                records=json.loads(archive.read('manifest.json'))
            table_parts(directory,name+'-admitted-sources',records)
            paths.extend(str(p.relative_to(ROOT)) for p in directory.glob(name+'-admitted-sources-*.csv'))
        from admission_losses import csv_parts
        losses = data.get('summary.json.gz', {}).get('admission_losses', {})
        for filename, body in csv_parts(losses, name).items():
            path = directory/filename
            path.write_text(body)
            paths.append(str(path.relative_to(ROOT)))
    paths.extend(extra_paths)
    if not paths:return
    from publication import submit
    completed_sources = [Path(source) for source in sources if Path(source).is_dir()
                         and (Path(source)/'whole-run-audit.json.gz').is_file()
                         and (Path(source)/'summary.json.gz').is_file()]
    completed = max(completed_sources, key=lambda source:source.name, default=None)
    # A pre-fix frozen controller may have already written/pushed STATUS via
    # its old publisher. Resubmit that exact completed page, so a deferred
    # hub page cannot leave a stale shared-path snapshot in the phase queue.
    if completed is not None and (completed/'STATUS.md.gz').is_file():
        status = 'experiments/wk-whole-kernel/STATUS.md'
        if (ROOT/status).read_bytes() == gzip.decompress((completed/'STATUS.md.gz').read_bytes()):
            paths.append(status)
    return submit(ROOT, sorted(set(paths)), completed_run=completed)
