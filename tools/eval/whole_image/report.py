#!/usr/bin/env python3
"""Reports only: join M2 idiom candidates and derive current-batch closures."""
from collections import Counter, defaultdict, deque
import csv
import gzip
import json
from pathlib import Path
import re
import shlex
import tarfile
from retention import RawDirectory, load_records
from native_dependencies import ebpf_callees

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / 'archive/experiments/wk-whole-kernel'


from tools.eval.cli import command as evaluation_command

def verifier_limitation(run, identity):
    path = run/'verifier-limitation.json.gz'
    if path.exists():
        with gzip.open(path, 'rt') as stream: note = json.load(stream)
        # The observed C6 contract defects do not describe the repaired image.
        if note['image'] == identity.get('input', {}).get('image.bzImage'):
            return note
    return None


def verifier_image_label(run):
    path = run/'identity.json.gz'
    identity = {}
    label = 'Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. '
    if path.exists():
        with gzip.open(path, 'rt') as stream: identity = json.load(stream)
        if identity.get('kernel_build'):
            image = identity['input']['image.bzImage']
            label = f'Canonical LLVM 18.1.3 IR; Linux L1 verifier, image `{image[:12]}` KVM, limits unchanged. '
    note = verifier_limitation(run, identity)
    return label + (note['text']+' ' if note else '')


def rerun_command(identity):
    argv = [*evaluation_command('tools/eval/whole_image/run.py'), '--watch']
    if identity.get('kernel_build'):
        argv.extend(['--kernel-build', str(identity['kernel_build'])])
    if identity.get('native_set'):
        argv.extend(['--native-set', str(identity['native_set'])])
    for field in ['native_preparation_set','native_boundary_data','native_support','preparation_linker_map']:
        if identity.get(field):argv.extend(['--'+field.replace('_','-'),str(identity[field])])
    if identity.get('preserve_source_bodies'):argv.append('--preserve-source-bodies')
    return shlex.join(argv)


def refresh_failure_diagnostics(run, rows):
    """Reparse saved load logs so a report never keeps an older parser's error."""
    # A reloaded reporter can still see an older imported runner while the
    # CLI retains its frozen snapshot. Refresh just the pure diagnostic API;
    # apply_verdict and named-body collection resolve these runner globals.
    import importlib
    import run as runner
    diagnostics = importlib.reload(importlib.import_module('verifier_diagnostics'))
    runner.classify = diagnostics.classify
    runner.verifier_failure = diagnostics.verifier_failure
    apply_verdict, completed_load_records = runner.apply_verdict, runner.completed_load_records
    from subprograms import configure_names
    path = run/'function-debug-names.tsv.gz'
    if path.exists():
        with gzip.open(path,'rt') as stream: configure_names(line.rstrip('\n').split('\t') for line in stream)
    else: configure_names([])
    for row in rows:
        row['admitted'] = False
        row['own_body_verdict'] = ('native' if row.get('native_entry') else
                                  'not_checked' if row.get('compiled',True) else 'not_compiled')
        if row.get('verification') == 'admitted':
            row.update(verification=row.get('load_verification','not_checked'),
                       verifier_class=row.get('load_verifier_class') or 'btf_name_ambiguous',
                       verifier_message=row.get('load_verifier_message','prior global proof does not identify this LLVM body'))
        row.pop('own_body_evidence',None)
        row.pop('subprogram_verdicts',None)
    by_id = {int(row['id']): row for row in rows}
    for path in sorted((run/'kvm').glob('*.tar.gz')):
        for index, saved in load_records(path):
            if index not in by_id: continue
            contents = {f'{index}.{kind}': data for kind, data in saved.items()}
            for index, measured in completed_load_records(contents, [index]).items():
                apply_verdict(by_id[index], measured, measured.pop('verifier_log'), measured.pop('libbpf_log'))
    from subprograms import collect_evidence
    evidence = collect_evidence(rows)
    with gzip.open(run/'subprogram-verdicts.jsonl.gz', 'wt') as stream:
        for record in evidence: stream.write(json.dumps(record, sort_keys=True)+'\n')


def recover_auxiliary(run, rows, inventory, refresh=True):
    """Read auxiliary verdicts from raw outputs of the original runner format."""
    original = {r['function'] for r in rows}
    auxiliary = {}
    with RawDirectory(run/'rows') as raw:
        for record in inventory:
            if record['function'] in original: continue
            index = int(record['id']); data = raw.read(f'{index}.json.gz')
            if data is None:
                continue
            row = json.loads(gzip.decompress(data))
            row.update(admitted=False, verification='not_loaded' if row['compiled'] else 'not_compiled')
            auxiliary[index] = row
    # The publisher reparses complete numeric triplets for originals and
    # auxiliaries together; intermediate capacity-attempt names are not IDs.
    values = list(auxiliary.values())
    if refresh: refresh_failure_diagnostics(run, values)
    return values


def idioms():
    # Diagnostic labels are reporting inputs, not disposable historical raw.
    tables = sorted((HERE/'idiom-candidates').glob('*.csv'))
    if tables:
        labels = {}
        for table in tables:
            with table.open() as stream:
                labels.update((row['function'], tuple(json.loads(row['idioms'])))
                              for row in csv.DictReader(stream))
        return labels
    archive = ROOT/'results/m2-closure-census-20261006.tar.gz'
    if not archive.exists(): return {}
    with tarfile.open(archive) as stream:
        data = json.load(stream.extractfile('m2-closure-census-20261006/census.json'))
    return {r['function']: tuple(sorted(r['idioms'])) for r in data['functions']}


def complete_functions(rows, graph):
    """Greatest fixed point: every reachable member admitted, no open edges."""
    admitted = {r['function'] for r in rows if r['admitted']}
    reverse = defaultdict(set); bad = set(graph) - admitted
    for name, record in graph.items():
        if int(record['indirect']): bad.add(name)
        for callee in ebpf_callees(record):
            if callee not in graph: bad.add(name)
            else: reverse[callee].add(name)
    queue = deque(bad)
    while queue:
        for caller in reverse[queue.popleft()]:
            if caller not in bad: bad.add(caller); queue.append(caller)
    return admitted - bad


def normalize_cause_label(value):
    # Provider graph positions vary per caller; they are not distinct causes.
    value=re.sub(r'^provider-imports-\d+-\d+:', 'provider-imports:', value)
    # Saved display labels clipped after the root's name, splitting one NULL
    # guard refusal by both spelling and name length. This exact compiler
    # diagnostic has one cause; retain individual roots in the function CSV.
    null_use=re.fullmatch(r'([^:]+): (?:error: )?checked NULL use: [^:]+: (.*)',value)
    if null_use and null_use[2].startswith('undefined pointer requires a defined sour'):
        return null_use[1]+': checked NULL use: undefined pointer requires a defined source operand'
    # Older codegen records use this label for LLVM's unsupported operation
    # diagnostic. The mandatory opcode row must count those real failures.
    if value == 'codegen: unsupported LLVM opcode':
        value = 'codegen: unimplemented opcode'
    # check_ptr_to_btf_access prints the pointee name at these two shared
    # checks. Record names (including generated storage IDs) are examples,
    # not different variable-offset or negative-access failure mechanisms.
    value = re.sub(r'\bptr_\S+(?= invalid (?:variable offset|negative access):)',
                   'ptr_<type>', value)
    # XCHG and CMPXCHG can stop at the same missing typed atomic-storage
    # requirement. Their decoded opcodes remain diagnostic breakdowns.
    value = re.sub(r'^(assembly: )opcode=[A-Za-z0-9_]+; '
                   r'(pointer exchange requires source alignment and typed pointer storage)$',
                   r'\1\2', value)
    # Provider names identify examples, not different linker mechanisms.
    return re.sub(r'^(component_link: component unit (?:source type|ABI) mismatch): .*',
                  r'\1: <symbol>', value)


def cause(row):
    if row.get('native_entry'): return 'native_entry: original native body; kfunc call boundary'
    if not row['compiled'] and row.get('compiler_cause'): return normalize_cause_label(row['compiler_cause'])
    if row.get('dependency_status') == 'dependency not compiled': return 'dependency not compiled'
    if row.get('dependency_status') == 'dependency binding unresolved': return 'dependency binding unresolved'
    stage = row['compiler_stage'] if not row['compiled'] else row.get('verifier_class', row['verification'])
    text = row.get('compiler_message', '') if not row['compiled'] else row.get('verifier_message', '')
    if row['compiled'] and row.get('verification') == 'link_failure' and (stage or '').startswith('linked_') and row.get('preparation_cause'):
        # Linked preparation runs the same compiler passes. Its terminal
        # phase stays in the row/log; opcode and source spelling must not
        # split a shared compiler cause into several smaller clusters.
        # Old saved rows retain their old partition until their raw logs
        # are enriched. That also keeps an in-flight old reporter compatible
        # with the independent audit importing this updated module.
        return normalize_cause_label(row['preparation_cause'])
    if stage == 'load_entry':
        stage = row.get('load_verifier_class') or stage
        text = row.get('load_verifier_message', text)
    elif stage == 'blocked_subprogram':
        return 'blocked_subprogram: '+(row.get('load_verifier_class') or 'other')
    if stage == 'memory_bounds' and 'access beyond struct' in text:
        return 'memory_bounds: access beyond BTF type bounds'
    if 'variadic functions are not supported' in text: text = 'unsupported variadic function ABI'
    elif "allocate output register for constraint" in text:
        match = re.search(r"constraint '([^']+)'", text)
        text = 'unsupported assembly register constraint '+(match[1] if match else '')
    elif 'Cannot select' in text: text = 'Cannot select '+text.split(' = ', 1)[-1].split(' ', 1)[0]
    elif 'inline asm' in text.lower() or 'inline assembly' in text.lower(): text = 'unsupported inline assembly'
    elif stage == 'unresolved_indirect_call': text = 'CALLX opcode 8d' if 'opcode 8d' in text else ''
    elif stage in {'uncompiled_callee', 'unavailable_body'}: text = ''
    elif stage == 'elf_section': text = 'function or data section cannot be linked by libbpf'
    elif stage == 'unresolved_symbol': text = 'unresolved extern or call binding'
    elif stage == 'call_structure' and text.startswith('recursive call from '): text = 'recursive call'
    elif stage == 'attachment': text = 'native function rejects tracing attachment'
    elif stage == 'program_context':
        text = ('native call requires RCU critical section protection'
                if 'requires RCU critical section protection' in text else
                'sleepable global called from non-sleepable program')
    elif stage == 'native_catalog': text = 'referenced kernel BTF ID is not a function'
    elif re.search(r'checked NULL use: [^:]+: undefined pointer requires a defined source operand',text):
        text = 'checked NULL use: undefined pointer requires a defined source operand'
    elif stage == 'btf_prototype' and 'must point to scalar, or struct with scalar' in text:
        text = 'native argument pointee must be scalar or a scalar-only struct'
    elif re.fullmatch(r'(?:LLVM ERROR: )?native-set \S+: '
                      r'unresolved compiler packet ABI at native boundary', text.strip()):
        # Normalize before the bounded display text can truncate the common
        # reason at different positions for different native target names.
        text = 'unresolved compiler packet ABI at native boundary'
    elif stage == 'pointer_provenance' and 'nonzero byte count requires a non-NULL buffer' in text:
        text = 'nonzero byte count requires a non-NULL buffer'
    else:
        # Stock messages include our encoded body name (or a legacy debug
        # name). It identifies evidence, not a different prototype failure.
        text = re.sub(r'(Global function |\bin )[^\s()]+(?=\(\))', r'\1<function>', text)
        text = re.sub(r'0x[0-9a-fA-F]+|\b\d+\b|R\d+|r\d+', '#', text)
        semantic_types = {'scalar','mem_or_null','map_value_or_null','map_value','fp','ctx','UNKNOWN'}
        text = re.sub(r"'([^']+)'",lambda match:match[0] if match[1] in semantic_types else "'<symbol>'",text)
        text = text[:90]
    return normalize_cause_label(stage + (': '+text if text else ''))


def owner(cause, candidates):
    if cause.startswith('blocked_subprogram: '): return owner(cause.split(': ',1)[1],candidates)
    category = cause.split(':',1)[0]
    if category == 'dependency not compiled': return 'P/U/V/SC (callees)'
    if category == 'assembly_decode': return 'P'
    if category == 'assembly_abi': return 'V'
    if category in {'batch_process','batch_timeout'}: return 'WK'
    if category in {'attachment', 'program_context'}: return 'RT / P'
    if category == 'native_catalog': return 'P'
    if 'native inline frames require EBPFOS_NATIVE_INLINE_IR' in cause: return 'WK'
    if 'native inline template target differs from source module' in cause: return 'SC'
    if category == 'kernel-globals' and 'live Linux allocation lacks real kernel storage' in cause: return 'U'
    if 'LLVM crash during DWARF finalization' in cause: return 'WK'
    if 'LLVM crash in finite-memory loop edge splitting' in cause: return 'U'
    if 'missing direct-call debug location' in cause:
        return 'U' if category == 'refine' else 'WK'
    if 'unmaterialized native function address' in cause: return 'SC'
    # P owns native binding availability and physical import ABI stops.
    # Callable values/closed indirect targets stay with SC, pointer proofs V.
    if category == 'unresolved_symbol': return 'P'
    if cause == 'native-boundary: source ABI differs from matching-image FUNC_PROTO': return 'P'
    if cause == 'native-boundary: outside module function lacks a checked native binding': return 'P'
    if cause == 'native-boundary: outside original function lacks a checked native binding': return 'P'
    if category in {'no_diagnostic_store', 'field_authority'}: return 'U'
    if category == 'koperation_registration': return 'U'
    if category == 'instruction' and 'last insn is not an exit or jmp' in cause: return 'U'
    if 'Named registers not implemented for this target' in cause: return 'P'
    if 'unimplemented opcode' in cause or 'unsupported LLVM opcode' in cause: return 'U'
    if category in {'pointer_provenance','memory_bounds','memory_alignment','offset_bounds','btf_prototype','btf_metadata','global_linkage','btf_failure','elf_section'}: return 'V'
    if category in {'unresolved_symbol','unresolved_indirect_call','uncompiled_callee','unavailable_body','call_structure','dependency binding unresolved'}: return 'SC'
    # MC has identified a segmented access. Its missing obligation is the
    # original per-CPU area's typed producer, owned by U, not instruction
    # decoding. Keep other assembly and exception recovery failures with P.
    if 'typed CPU/context storage' in cause: return 'U'
    if 'atomic memory update requires typed storage or instruction-result binding' in cause: return 'U'
    if 'pointer exchange requires source alignment and typed pointer storage' in cause: return 'V'
    if category == 'assembly_lifting': return 'P'
    if re.search(r'CTTZ|CTLZ|CTPOP', cause, re.I): return 'U'
    if 'abi' in cause.lower(): return 'V'
    if any(s in cause for s in ['assembly', 'inline asm', 'inline assembly', 'Cannot select', 'instruction']): return 'P'
    # Quoted type/register names also normalize to '<symbol>'. That report
    # placeholder does not identify an unresolved ELF symbol or a call edge.
    if any(s in cause for s in ['callee', 'body', 'indirect', 'unresolved_symbol', 'call_structure', 'component_link']): return 'SC'
    if any(s in cause for s in ['ownership', 'lock_state', 'loop_bound', 'stack', 'verifier_limit']): return 'U'
    if any(s in cause for s in ['types', 'btf_', 'pointer', 'bounds', 'global_linkage']): return 'V'
    if any(re.search(r'write|lock|alloc|refcount|per.cpu|loop', c) for c in candidates): return 'U'
    return 'V'


def compiler_cause(row, text):
    stage = row['compiler_stage']
    if 'unlowered x86 assembly:' in text:
        # RequireLowered emits source sites in order. A later exception
        # record must not replace an earlier missing CPU/storage contract
        # when ranking the function's first compiler failure.
        detail = text.split('unlowered x86 assembly:',1)[1].splitlines()[0].split(' in ',1)[0].strip()
        exception = re.match(r'exception opcode=(\w+) type=(\d+)',detail)
        if exception:
            reason = 'assembly: Linux exception recovery ('+exception[1]+', type '+exception[2]+')'
            return reason, reason
        if detail.startswith('segmented opcode='):
            reason = 'assembly: typed CPU/context storage binding required'
            return reason, reason
        return 'assembly: '+detail, detail
    if 'unimplemented opcode' in text:
        return stage+': unimplemented opcode', 'unimplemented opcode'
    if 'unmaterialized native function address' in text:
        diagnostic = next(line.strip() for line in text.splitlines()
                          if 'unmaterialized native function address' in line)
        return stage+': unmaterialized native function address', diagnostic
    if re.search(r'native-set \S+: source ABI differs from matching-image FUNC_PROTO', text):
        diagnostic = next(line.strip() for line in text.splitlines()
                          if 'source ABI differs from matching-image FUNC_PROTO' in line)
        return stage+': source ABI differs from matching-image FUNC_PROTO', diagnostic
    if 'inlinable function call in a function with debug info must have a !dbg location' in text:
        return stage+': missing direct-call debug location', text.strip()
    if ('PLEASE submit a bug report' in text and
            ('llvm::DIE::getUnitDie()' in text or 'llvm::DwarfDebug::finalizeModuleInfo()' in text)):
        return stage+': LLVM crash during DWARF finalization', text.strip()
    if ('PLEASE submit a bug report' in text and
            'ebpfos::FiniteMemoryLoopIterators::lower(' in text and 'llvm::SplitEdge(' in text):
        return stage+': LLVM crash in finite-memory loop edge splitting', text.strip()
    details = [('invalid register/token name', 'invalid register/token name'),
               ('{@cc', 'flag constraint {@cc..}'), ('{ax}', 'register constraint {ax}'),
               ('{cx}', 'register constraint {cx}'), ('invalid operand', 'invalid operand'),
               ("constraint 'q'", "register constraint q"),
               ('allocate output register for constraint', 'other register constraint'),
               ('inline asm', 'other inline assembly'), ('inline assembly', 'other inline assembly')]
    for pattern, label in details:
        if pattern in text:
            return stage+': x86 inline assembly reached BPF backend', label
    if 'Cannot select' in text:
        return stage+': unsupported LLVM opcode', 'Cannot select'
    diagnostic = next((line.strip() for line in text.splitlines()
                       if re.search(r'(?:^|\s)(?:LLVM ERROR:|error:)|BATCH_TIMEOUT', line)), text.strip())
    if 'stack limit is exceeded' in diagnostic:
        return stage+': BPF stack limit exceeded', 'BPF stack limit exceeded'
    if 'pass by value not supported' in diagnostic:
        return stage+': unsupported argument ABI', 'pass by value not supported'
    if re.search(r'too many arg(?:ument)?s|stack arguments are not supported', diagnostic):
        return stage+': unsupported argument ABI', 'too many arguments or unsupported stack arguments'
    # Source path, function and LLVM signature are diagnostic context, not a
    # distinct failure cause. Keep the complete log; normalize the final reason.
    if 'in function ' in diagnostic: diagnostic = diagnostic.rsplit(': ',1)[-1]
    normalized = dict(row, compiler_message=diagnostic)
    normalized.pop('compiler_cause',None)
    return cause(normalized), diagnostic


def enrich_compiler_failures(run, rows):
    from run import message
    with RawDirectory(run/'compile') as raw:
        for row in rows:
            if row['compiled'] or row.get('native_entry'): continue
            if row.get('native_boundary_unavailable'):
                # This post-lowering scope refusal follows successful import
                # and codegen. The saved structured guard is authoritative
                # even if an older reporter replaced its message with a
                # successful pass's progress/warnings.
                diagnostic = ('outside original functions cannot become BPF support: '+
                              ', '.join(row['native_boundary_unavailable']))
                row['compiler_cause'] = 'native-boundary: outside original function lacks a checked native binding'
                row['compiler_message'] = message(diagnostic)
                row['compiler_diagnostic'] = diagnostic
                continue
            # The module-cut guard runs after a successful lowering pass. Its
            # refusal is the failure; that pass's JSON progress or nonterminal
            # inline warning must not replace it.
            if row.get('compiler_message', '').startswith((
                    'outside module functions cannot become BPF support:',
                    'outside original functions cannot become BPF support:',
                    'lowering-introduced outside body requires a native binding:')):
                row['compiler_cause'] = 'native-boundary: outside module function lacks a checked native binding'
                row['compiler_diagnostic'] = row['compiler_message']
                continue
            data = raw.read(f'{row["id"]}/{row["compiler_stage"]}.gz')
            text = row.get('compiler_message', '')
            if data is not None: text = gzip.decompress(data).decode().split('\n', 1)[-1]
            row['compiler_message'] = message(text)
            row.pop('compiler_cause', None)
            row['compiler_cause'], row['compiler_diagnostic'] = compiler_cause(row, text)


def refresh_preparation_failures(run, rows):
    """Read actual preparation exits; a killed linker supplies no body verdict."""
    # Frozen controllers keep an older run.message alias. This stateless
    # report parser must follow the freshly reloaded report, not that alias.
    import importlib
    message = importlib.reload(importlib.import_module('verifier_diagnostics')).message
    identity = run/'identity.json.gz'
    recipes = []
    if identity.exists():
        with gzip.open(identity, 'rt') as stream: recipes = json.load(stream).get('lowering_stages', [])
    with RawDirectory(run/'link') as raw:
        for row in rows:
            row.pop('preparation_cause', None)
            if row.get('verification') != 'link_failure': continue
            hint = (row.get('verifier_class') or '').removeprefix('linked_')
            stages = dict.fromkeys(['compiled-dependencies','source','driver', *[stage[0] for stage in recipes], hint,'codegen'])
            for stage in stages:
                data = raw.read(f'{row["id"]}/{stage}.gz')
                if data is None: continue
                header, text = gzip.decompress(data).decode(errors='replace').split('\n', 1)
                rc = json.loads(header)['rc']
                if not rc: continue
                category = 'component_link' if stage in {'compiled-dependencies','source','driver'} else 'linked_'+stage
                diagnostic = message(text)
                if rc == -9:
                    category, diagnostic = 'batch_process', 'load preparation process killed by signal 9'
                elif rc == 124:
                    category, diagnostic = 'batch_timeout', 'load preparation exceeded compiler timeout'
                row.update(verifier_class=category, verifier_message=diagnostic,
                           preparation_stage=stage, preparation_rc=rc)
                if category.startswith('linked_'):
                    failed = dict(compiled=False, compiler_stage=stage,
                                  compiler_message=diagnostic)
                    normalized, detail = compiler_cause(failed, text)
                    row['preparation_cause'] = normalized
                    if normalized.endswith(': missing direct-call debug location'):
                        row['verifier_message'] = detail
                break


def dependency_rank(rows, graph, root_names=None, assembly=()):
    """Rank selected callers against the complete compilation inventory."""
    by_name = {r['function']:r for r in rows}
    unavailable_assembly = {r['function']:r for r in assembly
                            if r.get('status') == 'unavailable' and not r.get('lifted')}
    groups = defaultdict(set)
    reach = None
    native_edges = any(record.get('native_callees') for record in graph.values())
    for row in rows:
        if root_names is not None and row['function'] not in root_names: continue
        row.pop('dependency_status', None)
        row.pop('uncompiled_callees', None)
        row.pop('blocking_dependencies', None)
        row.pop('unresolved_compiled_callees', None)
        # A named body can admit in another load while its source closure
        # still needs an uncompiled callee. Rank that missing dependency
        # without replacing the body's real admission verdict.
        if not row['compiled']: continue
        symbols = re.findall(r"(?:find BTF for extern|bad call relo against|undefined symbol|resolve extern) '([^']+)'",
                             row.get('load_verifier_message', row.get('verifier_message', '')))
        row['unresolved_load_symbols'] = list(dict.fromkeys(symbols))
        blockers = row.get('blocking_callees')
        if native_edges:
            # Recompute old saved blocker lists against this run's actual
            # lowered edges. A declared name alone never changes the graph.
            blockers = None
        if blockers is None:
            # Older batches recorded the graph but not the missing closure.
            if reach is None:
                from reachability import Reachability
                reach = Reachability(graph)
            members, external, _ = reach(row['function'])
            blockers = sorted(n for n in members if n in by_name and not by_name[n]['compiled']) + sorted(external)
            row['blocking_callees'] = blockers
        missing = sorted({n for n in [*blockers, *symbols]
                          if n not in by_name or not by_name[n]['compiled']})
        row['blocking_dependencies'] = missing
        row['unresolved_compiled_callees'] = sorted({n for n in symbols
                                                    if n in by_name and by_name[n]['compiled']})
        # Keep the real load error and the absence of an own-body verdict. A
        # missing graph member is not itself a rejection of the caller body.
        # An extern with no inventory body is also an unavailable dependency;
        # this includes storage bindings, not only function bodies.
        stage = row.get('load_verifier_class') or row.get('verifier_class')
        if row.get('own_body_verdict', 'not_checked') == 'not_checked' and (
                stage == 'unresolved_symbol' or row.get('verification') == 'dependency_not_compiled'):
            if missing: row['dependency_status'] = 'dependency not compiled'
            elif row['unresolved_compiled_callees']: row['dependency_status'] = 'dependency binding unresolved'
        for dependency in missing: groups[dependency].add(row['function'])
    ranked = []
    for name,callers in sorted(groups.items(),key=lambda x:(-len(x[1]),x[0])):
        state = 'not compiled' if name in by_name else 'unavailable body or binding'
        failure = by_name[name].get('compiler_cause') if name in by_name else None
        lane = owner(failure or '',[]) if name in by_name else 'SC'
        # An absent IR body can have a concrete failure in the assembly
        # preparation. It is a dependency on that failed body, not evidence
        # of an open call binding. Keep the actual failing stage and message;
        # mentioning the caller ABI in a lifting failure is not an ABI failure.
        if name not in by_name and name in unavailable_assembly:
            source = unavailable_assembly[name]
            stage, diagnostic = next(((stage,source[key]) for stage,key in
                [('assembly_abi','abi_failure'),('assembly_decode','decode_failure'),
                 ('assembly_lifting','failure')] if source.get(key)), (None,None))
            if diagnostic:
                state, failure = 'unavailable assembly body', stage+': '+diagnostic
                lane = owner(failure,[])
        ranked.append(dict(callee=name,functions=len(callers),examples=sorted(callers)[:3],
                           state=state,compiler_cause=failure,owner=lane))
    return ranked


def compiled_binding_rank(rows):
    groups = defaultdict(set)
    for row in rows:
        if row.get('dependency_status') != 'dependency binding unresolved': continue
        for name in row['unresolved_compiled_callees']: groups[name].add(row['function'])
    return [dict(callee=name, functions=len(callers), examples=sorted(callers)[:3], owner='SC')
            for name,callers in sorted(groups.items(),key=lambda pair:(-len(pair[1]),pair[0]))]


def idiom_label(name):
    labels = {'kernel_field_write':'field write','kernel_global_write':'global write',
              'loop_no_static_bound':'unknown loop bound','pointer_traversal_candidate':'pointer walk',
              'rcu_pointer_load_candidate':'RCU pointer load','indirect_call':'indirect call',
              'per_cpu':'per CPU','may_write':'possible write','lock_acquire':'lock acquire',
              'lock_release':'lock release','lock_interrupt_state':'IRQ state','unknown':'unknown effects'}
    short = name.removeprefix('native_effect:')
    return labels.get(short, short.replace('_',' '))


def comparison_inputs(identity):
    """Compare compiler gradients only for the same IR and verifier image/BTF."""
    return {name: identity['input'][name]
            for name in ('linked-ir.bc', 'vmlinux.btf', 'image.bzImage')}


def canonical_source_inputs(identity):
    inputs = identity['input']
    if 'source_btf' not in inputs:
        return None
    return {name: inputs[name] for name in ('linked-ir.bc', 'source_btf')}


def history_archives(results):
    """Stream compact comparison archives, including externally bundled history."""
    results = Path(results); present = set()
    for path in sorted((results/'wk-history').glob('wk-*.tar.gz')):
        name = path.name.removesuffix('.tar.gz')
        if not re.fullmatch(r'wk-\d{8}T\d{6}Z', name): continue
        present.add(name)
        with tarfile.open(path, 'r|gz') as archive:
            yield name, archive
    bundled = results/'wk-history.tar.gz'
    if bundled.exists():
        with tarfile.open(bundled, 'r|gz') as outer:
            for member in outer:
                match = re.fullmatch(r'(?:\./)?wk-history/(wk-\d{8}T\d{6}Z)\.tar\.gz', member.name)
                if not member.isfile() or not match or match[1] in present: continue
                with tarfile.open(fileobj=outer.extractfile(member), mode='r|gz') as archive:
                    yield match[1], archive


def previous_reports(results, before, inputs=None):
    """Retained summary metadata survives published raw retirement."""
    results = Path(results); reports = {}
    for name, archive in history_archives(results):
        if name >= before: continue
        data, identity_payload = None, None
        for member in archive:
            if member.name == 'summary.json.gz':
                with gzip.GzipFile(fileobj=archive.extractfile(member)) as stream:
                    data = json.load(stream)
            elif member.name == 'identity.json.gz' and inputs is not None:
                # Streaming archives cannot seek back to an earlier member.
                # Keep its compressed bytes, decoding only if the summary
                # needs them; its own context may make this member irrelevant.
                identity_payload = archive.extractfile(member).read()
            if data is None:
                continue
            if inputs is None or 'comparison_inputs' in data:
                break
            if identity_payload is not None:
                data['comparison_inputs'] = comparison_inputs(json.loads(gzip.decompress(identity_payload)))
                break
        # Retention also archives abandoned setup/compilation attempts. They
        # are evidence, but have no completed report to use as a baseline.
        if data is None: continue
        if not data['diagnostic'] and not data.get('benchmark'): reports[name] = data
    # Prefer the current saved summary if it also has an older archive.
    for path in sorted(results.glob('wk-*/summary.json.gz')):
        if path.parent.name >= before: continue
        with gzip.open(path, 'rt') as stream: data = json.load(stream)
        if inputs is not None and 'comparison_inputs' not in data:
            identity = path.parent/'identity.json.gz'
            if identity.exists():
                with gzip.open(identity, 'rt') as stream:
                    data['comparison_inputs'] = comparison_inputs(json.load(stream))
        if not data['diagnostic'] and not data.get('benchmark'): reports[path.parent.name] = data
    return [reports[name] for name in sorted(reports)
            if inputs is None or reports[name].get('comparison_inputs') == inputs]


def _retained_identity(results, raw):
    """Read a run's own identity with the existing direct/archive text contract."""
    path = Path(results)/Path(raw).name/'identity.json.gz'
    if path.exists():
        with gzip.open(path, 'rt') as stream:
            return json.load(stream)
    for name, archive in history_archives(results):
        if name != Path(raw).name: continue
        for member in archive:
            if member.name == 'identity.json.gz':
                with gzip.open(archive.extractfile(member), 'rt') as stream:
                    return json.load(stream)
        break
    return None


def previous_source_report(results, before, canonical):
    """Find the latest production context without scanning every archived table."""
    for data in reversed(previous_reports(results, before)):
        identity = None
        if 'canonical_source_inputs' not in data:
            identity = _retained_identity(results, data['raw'])
            if identity is None: continue
            data['canonical_source_inputs'] = canonical_source_inputs(identity)
        if data['canonical_source_inputs'] != canonical:
            continue
        if 'comparison_inputs' not in data:
            if identity is None:
                identity = _retained_identity(results, data['raw'])
            if identity is None: continue
            data['comparison_inputs'] = comparison_inputs(identity)
        return data
    return None


def gradient_sets(rows, names=None):
    """Retain just source names for the three published gradients."""
    metrics = ('compiled', 'admitted', 'closure_complete')
    result = {key:set() for key in metrics}
    for row in rows:
        if names is not None and row['function'] not in names: continue
        for metric in metrics:
            if row[metric]: result[metric].add(row['function'])
    return result


def previous_gradients(previous, names=None):
    """Stream direct or archived evidence without retaining dependency arrays."""
    previous = Path(previous)
    table = previous / 'per-function.jsonl.gz'
    try:
        saved = gzip.open(table, 'rt')
    except FileNotFoundError:
        for name, archive in history_archives(previous.parent):
            if name != previous.name: continue
            for member in archive:
                if member.name == 'per-function.jsonl.gz':
                    with gzip.open(archive.extractfile(member), 'rt') as stream:
                        before = gradient_sets(map(json.loads, stream), names)
                    break
            else: raise ValueError(f'{name}: retained per-function table missing')
            break
        else: raise FileNotFoundError(table)
    else:
        with saved: before = gradient_sets(map(json.loads, saved), names)
    return before


def gradient_delta(rows, previous, names=None):
    """Count gains and losses by source name without retaining old closure lists."""
    before = previous_gradients(previous, names)
    after = gradient_sets(rows, names)
    return {key:dict(net=len(after[key])-len(before[key]),
                     gained=len(after[key]-before[key]), lost=len(before[key]-after[key]))
            for key in before}


def failure_clusters(rows, auxiliary=()):
    """Rank causes, deriving missing breakdown labels from the source census."""
    groups = defaultdict(list)
    for row in rows:
        if not row['admitted']: groups[cause(row)].append(row)
    candidates = idioms() if any('idiom_candidates' not in row
        for members in groups.values() for row in members) else {}
    clusters = []
    callee_lanes = {r['function']:owner(r.get('compiler_cause',''),[]) for r in [*rows,*auxiliary] if not r['compiled']}
    for normalized, members in sorted(groups.items(), key=lambda pair:(-len(pair[1]),pair[0])):
        breakdown = Counter((r.get('idiom_annotation_status',
            'available' if 'idiom_candidates' in r or r['function'] in candidates else 'unavailable'),
            tuple(r['idiom_candidates'] if 'idiom_candidates' in r
                  else candidates.get(r['function'], ()))) for r in members)
        diagnostics = Counter(r.get('compiler_diagnostic',r.get('verifier_message','')) for r in members)
        lane = owner(normalized,[])
        if normalized == 'dependency not compiled':
            lanes = {callee_lanes.get(n,'SC') for r in members for n in r['blocking_dependencies']}
            lane = '/'.join(n for n in ['P','U','V','SC'] if n in lanes)+' (callees)'
        clusters.append(dict(cause=normalized, functions=len(members), owner=lane,
            examples=sorted(r['function'] for r in members)[:3],
            idiom_breakdown=[dict(annotation_status=status,idioms=list(i),functions=n)
                            for (status,i),n in breakdown.most_common()],
            diagnostic_breakdown=[dict(message=m,functions=n) for m,n in diagnostics.most_common()]))
    return clusters


def page_clusters(clusters, max_rows=20):
    required=[]
    absent=[]
    for match, empty in [
            (lambda c:c['cause']=='dependency not compiled',
             dict(cause='dependency not compiled',functions=0,owner='P/U/V/SC (callees)')),
            (lambda c:c['cause'].startswith('assembly: '),
             dict(cause='assembly: inline asm',functions=0,owner='P/U')),
            (lambda c:c['cause']=='codegen: unimplemented opcode',
             dict(cause='codegen: unimplemented opcode',functions=0,owner='U'))]:
        found=next((c for c in clusters if match(c)),None)
        if found is not None: required.append(found)
        else: absent.append(empty)
    selected=required+[c for c in clusters if c not in required][:max_rows-len(required)-len(absent)]
    # Keep the full normalized-cause ranking's order, including any mandatory
    # row selected below the page cutoff. Breakdowns remain in summary.json.gz.
    # Explicit zero display rows document resolved mandatory categories without
    # inventing failures in the complete cluster table or changing its ranking.
    return [c for c in clusters if c in selected]+absent


def incremental_measurement(metrics, prior_report=None):
    # A saved-log reparse is not another compiler/KVM phase. Once the cache
    # clock includes publication/retention, retain the original phase scope.
    if metrics.get('complete') and prior_report and 'incremental' in prior_report:
        return prior_report['incremental']
    return dict(pre_report_seconds=metrics['elapsed_seconds'], operations=metrics['operations'])


def publish(run, rows, inventory, limit, auxiliary=()):
    # The early compiler checkpoint may already have imported this publisher.
    # Refresh only its stateless reporting code at the joined-worker boundary.
    import importlib
    importlib.reload(importlib.import_module('retention'))
    importlib.reload(importlib.import_module('evidence'))
    importlib.reload(importlib.import_module('hub_board'))
    run = run.resolve()
    prior_report = None
    if (run/'summary.json.gz').exists():
        with gzip.open(run/'summary.json.gz','rt') as stream: prior_report = json.load(stream)
    candidates = idioms(); graph = {r['function']: r for r in inventory}
    if not auxiliary: auxiliary = recover_auxiliary(run, rows, inventory, refresh=False)
    refresh_failure_diagnostics(run, [*rows, *auxiliary])
    refresh_preparation_failures(run, [*rows, *auxiliary])
    enrich_compiler_failures(run, [*rows, *auxiliary])
    assembly = []
    if (run/'assembly-report.json.gz').exists():
        with gzip.open(run/'assembly-report.json.gz','rt') as stream:
            assembly = json.load(stream).get('functions',[])
    dependencies = dependency_rank([*rows, *auxiliary], graph, assembly=assembly)
    compiled_bindings = compiled_binding_rank([*rows, *auxiliary])
    complete = complete_functions([*rows, *auxiliary], graph) & {r['function'] for r in rows}
    for row in rows:
        row['idiom_candidates'] = list(candidates.get(row['function'], ()))
        row['idiom_annotation_status'] = 'available' if row['function'] in candidates else 'unavailable'
        row['closure_complete'] = row['function'] in complete
        row.setdefault('own_body_verdict', 'not_compiled' if not row['compiled'] else 'not_checked')
        row['own_body_admitted'] = row['admitted']
    clusters = failure_clusters(rows, auxiliary)
    for row in rows:
        if not row['admitted']:
            row['failure_cause'] = cause(row)
            row['failure_owner'] = owner(row['failure_cause'], [])
    summary = dict(denominator=20965, measured=len(rows), compiled=sum(r['compiled'] for r in rows),
        admitted=sum(r['admitted'] for r in rows), closure_complete=len(complete),
        statuses=dict(Counter(r['verification'] for r in rows)), clusters=clusters, blocking_callees=dependencies,
        raw=str(Path('results')/run.relative_to((ROOT/'results').resolve())), diagnostic=bool(limit))
    summary['own_body_admitted'] = summary['admitted']
    summary['idiom_annotation_coverage'] = dict(Counter(r['idiom_annotation_status'] for r in rows))
    from busybox_coverage import measure as measure_busybox, trace_names, line as busybox_line
    trace = ROOT/'experiments/m2-busybox-set/canonical-executed.tsv'
    if trace.exists():
        summary['busybox'] = measure_busybox([*rows, *auxiliary], graph, trace_names(trace))
        summary['busybox']['trace'] = str(trace.relative_to(ROOT))
    summary['native_dependencies'] = dict(
        entries=sorted({r['native_entry'] for r in inventory if r.get('native_entry')}),
        caller_functions=sum(bool(r.get('native_callees')) for r in inventory),
        original_callers=sum(bool(graph[r['function']].get('native_callees')) for r in rows),
        own_body_admitted_callers=sum(r['admitted'] and bool(graph[r['function']].get('native_callees')) for r in rows),
        closure_complete_callers=sum(r['function'] in complete and bool(graph[r['function']].get('native_callees')) for r in rows),
        caller_edges=sum(len(set(filter(None, r.get('native_callees', '').split(','))))
                         for r in inventory),
        accounting='compiler-marked kfunc calls satisfy dependencies; native bodies are not eBPF admissions')
    from native_callers import failures as native_failures, line as native_failure_line
    summary['native_dependencies'].update(native_failures(rows, graph, auxiliary,
                                                        summary.get('busybox')))
    cache_identity={}
    if (run/'identity.json.gz').exists():
        with gzip.open(run/'identity.json.gz','rt') as stream: cache_identity=json.load(stream)
    summary['benchmark'] = bool(cache_identity.get('compiler_snapshot') and not cache_identity.get('stock_baseline'))
    metrics = run/'cache-metrics.json.gz'
    if metrics.exists():
        with gzip.open(metrics,'rt') as stream: cached=json.load(stream)
        summary['incremental'] = incremental_measurement(cached, prior_report)
    summary['unresolved_compiled_bindings'] = compiled_bindings
    summary['measurement'] = 'per-subprogram'
    summary['name_attribution'] = 'encoded LLVM names; ambiguous legacy source names withheld'
    summary['own_body_statuses'] = dict(Counter(r['own_body_verdict'] for r in rows))
    with gzip.open(run/'identity.json.gz','rt') as stream: identity = json.load(stream)
    note = verifier_limitation(run, identity)
    if note: summary['verifier_limitation'] = note
    summary['comparison_inputs'] = comparison_inputs(identity)
    summary['canonical_source_inputs'] = canonical_source_inputs(identity)
    summary['measurement_protocol'] = identity.get('measurement_protocol',dict(verifier_log_level=1,section_layout='native labels retained'))
    repair = run/'measurement-driver-repair.json.gz'
    if repair.exists():
        with gzip.open(repair,'rt') as stream: summary['measurement_repair'] = json.load(stream)['reason']
    summary['shared_state_external'] = all(r.get('shared_state_external',False) for r in rows)
    summary['auxiliary'] = dict(measured=len(auxiliary), compiled=sum(r['compiled'] for r in auxiliary),
                               admitted=sum(r['admitted'] for r in auxiliary))
    with gzip.open(run/'auxiliary-functions.jsonl.gz', 'wt') as stream:
        for row in sorted(auxiliary, key=lambda r:r['id']): stream.write(json.dumps(row, sort_keys=True)+'\n')
    previous = previous_reports(ROOT/'results', run.name, summary['comparison_inputs'])
    if previous and not limit:
        old = previous[-1]
        summary['delta'] = {key:summary[key]-old[key] for key in ['compiled', 'admitted', 'closure_complete']}
        summary['previous'] = old['raw']
        summary['gradient_delta'] = gradient_delta(rows, ROOT / old['raw'])
        old_protocol = old.get('measurement_protocol',dict(verifier_log_level=1,section_layout='native labels retained'))
        if summary['measurement_protocol'] != old_protocol:
            changes = []
            if summary['measurement_protocol']['verifier_log_level'] != old_protocol['verifier_log_level']:
                changes.append('Stock log level '+str(summary['measurement_protocol']['verifier_log_level'])+' retains earlier successful global checks')
            if summary['measurement_protocol']['section_layout'] != old_protocol['section_layout']:
                changes.append('ordinary BPF sections let libbpf link native init/function/data sections')
            summary['measurement_repair'] = '; '.join(changes)+'. Source bodies and prototypes are unchanged'
    elif not limit and summary['canonical_source_inputs']:
        old = previous_source_report(ROOT/'results', run.name, summary['canonical_source_inputs'])
        if old:
            summary['input_transition'] = dict(previous=old['raw'],
                gradient_delta=gradient_delta(rows, ROOT/old['raw']),
                previous_image=old['comparison_inputs']['image.bzImage'],
                current_image=summary['comparison_inputs']['image.bzImage'])
    loss_baseline = summary.get('previous') or summary.get('input_transition', {}).get('previous')
    if loss_baseline:
        from admission_losses import measure as measure_losses
        summary['admission_losses'] = measure_losses(rows,
            previous_gradients(ROOT/loss_baseline), loss_baseline,
            trace_names(trace) if trace.exists() else ())
    if prior_report and prior_report.get('measurement') != 'per-subprogram':
        summary['attribution_delta'] = {key:summary[key]-prior_report[key]
                                       for key in ['admitted','closure_complete']}
    elif prior_report and 'attribution_delta' in prior_report:
        summary['attribution_delta'] = {key:summary[key]-prior_report[key]+value
                                       for key,value in prior_report['attribution_delta'].items()}
    elif prior_report and prior_report.get('name_attribution') != summary['name_attribution']:
        summary['attribution_delta'] = {key:summary[key]-prior_report[key] for key in ['admitted','closure_complete']}
    with gzip.open(run/'summary.json.gz', 'wt') as stream: json.dump(summary, stream, indent=2)
    with gzip.open(run/'per-function.jsonl.gz', 'wt') as stream:
        for row in sorted(rows, key=lambda r:r['id']): stream.write(json.dumps(row, sort_keys=True)+'\n')
    header = '# Whole-image batch\n\n'
    if limit: header += f'**Diagnostic prefix only: {len(rows)} functions; full image unmeasured.**\n\n'
    header += (f'Last completed run: compiled **{summary["compiled"]}/20,965**; own-body admitted **{summary["admitted"]}/20,965**; '
        f'closure-complete **{summary["closure_complete"]}/20,965**. '
        'All-eBPF boot/BusyBox untested.\n\n')
    if summary['native_dependencies']['caller_edges']:
        header += ('Compiler-marked native kfunc calls satisfy dependencies; '
                   'native bodies receive no eBPF admission credit.\n\n')
    if 'busybox' in summary:
        header += busybox_line(summary['busybox'])+'\n\n'
    # This is a published historical repair plan, not a current-run verdict.
    # Reconstruct its requested one-line worklist from the durable extract so
    # a fresh full summary cannot erase it or reuse an unrelated live paragraph.
    worklist = ROOT/'archive/history/wk-runs/wk-20261013T184705Z-busybox-worklist/counts-01.csv'
    if worklist.is_file():
        with worklist.open() as stream:
            counts = {row['metric']: row['value'] for row in csv.DictReader(stream)}
        owners = json.loads(counts['body_failures_by_owner'])
        header += (f'BusyBox worklist (`184705Z`): **{int(counts["union_bodies"]):,} bodies '
            f'+{counts["external_targets"]} open targets; {counts["own_body_admitted"]} own-body admitted**. '
            f'Missing admission: **{int(counts["non_native_own_not_admitted"]):,}** ('+
            '; '.join(f'{lane} {number:,}' for lane, number in sorted(owners.items(), key=lambda item: -item[1]))+
            f'), plus {counts["native_provided"]} provided native bodies. Recorded-graph 80% minimum: '
            f'**{int(counts["minimum_functions"]):,} function repairs +{counts["mandatory_external"]} bindings**. '
            '[Complete list/cause groups and greedy proof](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).\n\n')
    native_line = native_failure_line(summary['native_dependencies'])
    if native_line:
        header += native_line+'\n\n'
    if 'delta' in summary:
        labels = dict(compiled='compiled', admitted='own-body admitted', closure_complete='closure-complete')
        header += 'Delta from previous full run on the same IR/BTF/guest image: '+ '; '.join(
            f'{labels[key]} {value["net"]:+d} ({value["gained"]} gained/{value["lost"]} lost)'
            for key,value in summary['gradient_delta'].items())+'. No per-rule attribution.\n\n'
    elif 'input_transition' in summary:
        transition = summary['input_transition']
        labels = dict(compiled='compiled', admitted='own-body admitted', closure_complete='closure-complete')
        header += 'Compiler/image-context delta versus `'+Path(transition['previous']).name+'`: '+ '; '.join(
            f'{labels[key]} {value["net"]:+d} ({value["gained"]} gained/{value["lost"]} lost)'
            for key,value in transition['gradient_delta'].items())+'. Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution.\n\n'
    elif not limit:
        header += 'First full run on this IR/BTF/guest image; no comparable prior delta.\n\n'
    if summary.get('admission_losses'):
        from admission_losses import line as loss_line
        text = loss_line(summary['admission_losses'])
        if text:
            header += text+'\n\n'
    if 'measurement_repair' in summary:
        header += 'This run also repairs measurement: '+summary['measurement_repair']+'. Admission changes include this repair, not just compiler rules.\n\n'
    if 'attribution_delta' in summary:
        header += ('Saved-log attribution correction in this same run: '+', '.join(
            f'{k} {v:+d}' for k,v in summary['attribution_delta'].items())+
            '; no new compiler run.\n\n')
    if not summary['shared_state_external']:
        header += ('Baseline limitation: isolated mutable state was private during O2, which can fold reads and remove writes. '
                   'These counts describe that compiler output; the next full run preserves shared-state visibility.\n\n')
    elif previous and not previous[-1].get('shared_state_external',False) and not limit:
        header += 'The delta also includes the batch repair preserving shared-state visibility; it cannot be attributed to one owner rule.\n\n'
    header += (verifier_image_label(run) +
        'Own-body admission is named global-function success, including failed loads. '
        'Callees use real global bodies; compiler-kept static helpers are checked in caller context. '
        'Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. ')
    if identity.get('source_key'):
        header += f'Compiler recipe `{identity["source_key"][:12]}`. '
    header = header.rstrip()+'\n\n'
    if 'incremental' in summary:
        metrics=summary['incremental']; operations=metrics['operations']
        phase='Content-addressed rerun' if any(value and name.startswith('lower/') and name.endswith('_reused')
            for name,value in operations.items()) else 'Initial compile-cache population'
        header += (f'{phase}: {metrics["pre_report_seconds"]:.1f}s before reporting/audit; '
            f'load cache lookups (including recovery): {operations.get("stock_load_reused",0)} hits / '
            f'{operations.get("stock_load_executed",0)} misses. '
            'Cached logs receive the same named-body/closure audit.')
        timing=ROOT/'results/wk-cache/single-pass-timing.json.gz'
        if timing.exists():
            with gzip.open(timing,'rt') as stream: measured=json.load(stream)
            if comparison_inputs({'input':measured['input']}) == summary['comparison_inputs']:
                from single_pass_benchmark import timing_line
                header += ' '+timing_line(measured)
        header += '\n\n'
    if summary['measurement_protocol']['verifier_log_level'] == 1:
        header += 'Stock log level 1 discards earlier successful checks; missing named verdicts remain unmeasured.\n\n'
    if summary['statuses'].get('not_checked') and any(c['cause'].startswith('btf_name_ambiguous') for c in clusters):
        header += 'Legacy BTF source names can collide between distinct IR bodies; ambiguous saved verdicts are withheld. The active run uses distinct measurement names.\n\n'
    header += '| Normalized cause | Functions | Owner |\n|---|---:|---|\n'
    for c in page_clusters(clusters, max_rows=12):
        label = c['cause'].replace('|','/').replace('\n',' ')
        if label.startswith('assembly: '): label = 'inline assembly: '+label.removeprefix('assembly: ')
        elif label == 'no_diagnostic_store': label = 'verifier stopped at memory store without diagnostic'
        elif label == 'no_diagnostic': label = 'verifier stopped without diagnostic'
        header += f'| {label} | {c["functions"]} | {c["owner"]} |\n'
    header += '\nCallees/bindings ranked by compiled functions blocked (overlapping): '+ '; '.join(
        '`'+d['callee']+'` '+str(d['functions'])+' ('+d['state']+', '+d['owner']+')' for d in dependencies[:5])+'.'
    if compiled_bindings:
        header += ' Unresolved extern bindings to compiled functions (SC): '+ '; '.join(
            '`'+d['callee']+'` '+str(d['functions']) for d in compiled_bindings[:3])+'.'
    header += '\n\n'
    header += (f'Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. '
        f'[Analysis/CSV](../../docs/history/wk-runs/{run.name}.md); '
        f'full cause/idiom/callee breakdown and named flags: `results/wk-history/{run.name}.tar.gz`. '
        'Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.\n\n'
        f'Rerun: `{rerun_command(identity)}`.')
    if (ROOT/'.build/wk-whole-kernel/single-pass-benchmark.json').exists():
        header += ' Single-pass loop-rule timing queued after initial cache population.'
    header += '\n'
    if not identity.get('kernel_build') and not identity.get('native_set'):
        from closed_status import page, table
        header = page(summary, identity, limit)
        with gzip.open(run/'STATUS.csv.gz', 'wt') as stream:
            stream.write(table(summary))
    else:
        from hub_board import preserve
        header = preserve(header)
    with gzip.open(run/'STATUS.md.gz', 'wt') as stream: stream.write(header)
    # Report construction precedes audit_results. Keep prospective counts in
    # this run until publish_status installs them after the saved-record audit;
    # another owned publisher can otherwise commit the live headline early.
    return summary
