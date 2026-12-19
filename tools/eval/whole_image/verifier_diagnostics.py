"""Stateless classification of retained verifier diagnostics; no load policy."""
import re

# An admission note: "func#N relies on verifier option A" (docs/design/verifier-scope.md).
ADMISSION = re.compile(r"^func#\d+ relies on verifier option [A-F]\b")

REFERENCE_ERROR = (r"^arg#\d+ is neither owning or non-owning ref$|"
                   r"^release kernel function \S+ expects refcounted PTR_TO_BTF_ID$")

DIAGNOSTIC = re.compile(r"native sequence requires|eBPFOS component context range crosses|Tracing programs must provide btf_id|invalid mem access|invalid access to|access beyond|type=.*expected=|invalid bpf_context|"
    r"not allowed|disallowed|prohibited|unsupported|unreleased reference|recursive call|infinite loop|back-edge|"
    r"too (?:many|large|complex)|out of bounds|not a scalar|exceeds|unbounded|min value is negative|max value is outside|must be|expected.*(?:type|pointer)|"
    r"unrecognized|unknown opcode|invalid func|invalid.*BTF|BTF.*invalid|callback function not static|last insn is not an exit or jmp|"
    r"is not a global function|arg\d+ in \S+\(\) is not a pointer to context|pointer store:|misaligned access|Possibly NULL pointer passed to trusted arg\d+|map is exclusively owned by another BPF program|write into map forbidden|only read is supported|"
    r"arg#\d+ pointer type .* must point to scalar, or struct with scalar|arg#\d+ nonzero byte count requires a non-NULL buffer|"
    r"^Boolean result is not zero or one$|^R\d+ native input has only its low \d+ bits initialized$|"
    r"^kernel global store (?:requires|lacks)|^struct \S+ doesn't have field at offset \d+|"
    r"^callx requires a non-NULL|kfunc btf_id \d+ is not registered as a KOperation|"
    r"^native function \S+ requires a complete memory contract$|"
    r"bad relo|undefined symbol|failed to (?:resolve|find BTF|find the address for kernel symbol)|not supported|do not support|"
    r"^Attaching tracing programs to function '.*' is rejected\.|"
    r"^Attaching \S+ to __noreturn function '.*' is rejected\.|"
    r"^sleepable global function .* called in non-sleepable prog\b|"
    r"^kernel func \S+ requires RCU critical section protection\b|"
    r"^R\d+ tried to subtract pointer from scalar\b|"
    r"^R\d+ is ptr_\S* access (?:percpu|user) memory: off=-?\d+$|"
    r"^misaligned (?:flow keys|\w+) access off .+ size \d+$|"
    r"^reading from stack off -?\d+\+\d+ size \d+, slot poisoned by dead code elimination$|"
    rf"{REFERENCE_ERROR}|"
    r"^kernel btf_id\s*\d+ is not a function\b|"
    r"return value not void or scalar|replacement requires a scalar or void result|\bR\d+ !read_ok\b|invalid|cannot", re.I)



def message(text):
    lines = text.splitlines()
    for line in lines:
        if re.search(r'(?:^|\s)(?:LLVM ERROR:|error:)|BATCH_TIMEOUT|Cannot select|unsupported|too many args|^component unit ', line, re.I):
            return line.strip()[:1000]
    return next((l.strip()[:1000] for l in reversed(lines) if l.strip()), '')


def classify(text):
    # Measurement names identify bodies, not the kind of verifier error.
    # Their __wk_btf_ prefix previously turned unrelated call errors into
    # BTF-metadata failures solely because a function name was printed.
    text = re.sub(r'__wk_btf_[0-9a-f]+', '<function>', text)
    if text.startswith('recursive call '):
        return 'call_structure'
    if re.match(r'^misaligned (?:flow keys|\w+) access\b', text):
        return 'memory_alignment'
    if re.search(r'invalid negative access|^negative offset ctx ptr', text):
        return 'memory_bounds'
    if re.match(r'The function \S+ arg\d+ type ', text):
        return 'btf_prototype'
    if re.match(r'math between \S+ pointer ', text):
        return 'pointer_provenance'
    if text == 'Boolean result is not zero or one':
        return 'return_abi'
    if re.fullmatch(r'R\d+ native input has only its low \d+ bits initialized', text):
        return 'native_argument_width'
    if text == 'kernel global store requires a fixed scalar span':
        return 'memory_bounds'
    if text.startswith('kernel global store lacks source authority:'):
        return 'field_authority'
    if re.fullmatch(r"struct \S+ doesn't have field at offset \d+", text):
        return 'btf_metadata'
    if text.startswith('callx requires a non-NULL'):
        return 'btf_metadata'
    if text.startswith('native sequence requires the privileged trusted kernel tier'):
        return 'native_sequence'
    if text.startswith('eBPFOS component context range crosses'):
        return 'context_memory_contract'
    if text == 'Tracing programs must provide btf_id' or text.startswith('invalid bpf_context access'):
        return 'program_context'
    if re.fullmatch(r'R\d+ is not a scalar', text):
        return 'scalar_argument'
    if text == 'invalid size of register spill':
        return 'stack'
    if text.startswith('BPF_ATOMIC stores into'):
        return 'memory_write_authority'
    if text.startswith('program must be sleepable'):
        return 'program_context'
    if text.startswith('math between ctx pointer'):
        return 'pointer_provenance'
    if re.search(r'\bvariable args (?:is |are )?(?:unsupported|not supported)\b', text):
        return 'native_variadic_abi'
    if re.search(r'^pointer store: field authority\b', text, re.I):
        return 'field_authority'
    if re.fullmatch(r'cannot access ptr member \S+ with moff \d+ in struct \S+ with off \d+ size \d+', text.strip()):
        return 'pointer_member_access'
    if re.search(r'^misaligned access\b', text, re.I):
        return 'memory_alignment'
    if re.search(r'^callback function not static\b|^[\w.$]+\(\) is not a global function$|^Cannot replace static functions$', text, re.I):
        return 'global_linkage'
    if (re.search(r'^arg\d+ in \S+\(\) is not a pointer to context$', text) or
            re.fullmatch(r"func '[^']+' size \d+ must be 8", text.strip())):
        return 'program_context'
    if re.search(r'^last insn is not an exit or jmp\b',text,re.I):
        return 'instruction'
    if re.search(r"^Attaching tracing programs to function '.*' is rejected\.", text):
        return 'attachment'
    if re.search(r"^Attaching \S+ to __noreturn function '.*' is rejected\.", text):
        return 'attachment'
    if re.search(r'^sleepable global function .* called in non-sleepable prog\b', text):
        return 'program_context'
    if re.search(r'^calling kernel function \S+ is not allowed\b', text):
        return 'native_call_permission'
    if re.search(r'^native function \S+ requires a complete memory contract$', text):
        return 'native_call_contract'
    if text == 'native prototype cannot transfer a modeled reference' or re.match(REFERENCE_ERROR, text):
        return 'ownership'
    if re.fullmatch(r'global function \S+ cannot call native code with modeled resources held', text.strip()):
        return 'native_call_context'
    if re.search(r'^kernel func \S+ requires RCU critical section protection\b',text):
        return 'program_context'
    if re.search(r'^R\d+ tried to subtract pointer from scalar\b',text):
        return 'pointer_provenance'
    if re.match(r'^R\d+ is ptr_\S* access (?:percpu|user) memory:', text):
        return 'pointer_provenance'
    register_type = re.fullmatch(r'R\d+ type=\S+ expected=(.+)', text.strip())
    if register_type and any(re.fullmatch(r'fp|\w*ptr\w*', kind.strip())
                             for kind in register_type[1].split(',')):
        return 'pointer_provenance'
    if re.search(r'^pointer store: destination is not writable$|^R\d+ cannot write into rdonly_\w+$', text):
        return 'memory_write_authority'
    if re.search(r'^R\d+ is \S+ invalid variable offset:', text):
        return 'offset_bounds'
    if re.search(r'^kernel btf_id\s*\d+ is not a function\b', text):
        return 'native_catalog'
    if work:=re.search(r'^processed (\d+) insns \(limit (\d+)\)',text,re.I):
        return 'verifier_limit' if int(work[1])>=int(work[2]) else 'no_diagnostic'
    if text.startswith('no terminating verifier diagnostic'):
        return 'no_diagnostic_store' if 'memory store' in text else 'no_diagnostic'
    if re.search(r"^libbpf:.*bad (?:call|map) relo.*in section '",text,re.I):
        return 'elf_section'
    if re.search(r'^libbpf:.*unrecognized extern section\b',text,re.I): return 'elf_section'
    if re.search(r'^libbpf:.*(?:find BTF for extern|bad .*relo|undefined symbol|failed to resolve)',text,re.I):
        return 'unresolved_symbol'
    if re.search(r'unknown opcode (?:0x)?8d\b',text,re.I): return 'unresolved_indirect_call'
    if re.search(r'kfunc btf_id \d+ is not registered as a KOperation',text,re.I):
        return 'koperation_registration'
    for pattern, category in [
        ('map is exclusively owned by another BPF program', 'map_ownership'),
        ('write into map forbidden|only read is supported', 'memory_write_authority'),
        (r'\bR\d+ !read_ok\b', 'register_initialization'),
        ('dereference of modified percpu_ptr_|invalid mem access|pointer arithmetic.*prohibited|bitwise operator.*pointer prohibited|Possibly NULL pointer passed to trusted arg\\d+|nonzero byte count requires a non-NULL buffer', 'pointer_provenance'), ('invalid access to|access beyond', 'memory_bounds'),
        ('unbounded|min value is negative|max value is outside|out of bounds', 'offset_bounds'),
        ('infinite loop|back-edge|loop is not bounded', 'loop_bound'),
        ('too large|too many|too complex|complexity', 'verifier_limit'),
        ('return value not void or scalar|replacement requires a scalar or void result|At subprogram exit.*not a scalar', 'return_abi'),
        ('arg#|argument|Caller passes invalid args|prototype|return type|btf.*func', 'btf_prototype'),
        ('unreleased|reference|ref_obj', 'ownership'), ('lock', 'lock_state'),
        ('subprog|call stack|call depth|recursive', 'call_structure'),
        ('extern|relo|resolve|undefined symbol|failed to find the address for kernel symbol', 'unresolved_symbol'), (r'\bBTF\b', 'btf_metadata'),
        ('stack', 'stack'), ('invalid.*insn|unknown opcode', 'instruction'),
    ]:
        if re.search(pattern, text, re.I): return category
    return 'other'


def verifier_failure(text):
    """Find the terminating diagnostic, before verifier statistics."""
    # Statistics terminate the raw verifier log. Retained stderr can append
    # libbpf messages for a subsequent program; those are not its rejection.
    lines = re.split(r'^verification time ', text, maxsplit=1, flags=re.M)[0].splitlines()

    # BTF setup can print a failed optional argument description and still
    # continue verification. Static-call argument tags do this too. A later
    # instruction proves that such a diagnostic did not terminate the load.
    last_instruction_line = -1
    last_instruction = None
    # Limits can leave millions of instruction/state lines. Only the final
    # instruction and the diagnostic tail determine this result.
    for n in range(len(lines) - 1, -1, -1):
        if match := re.match(r'^\s*(\d+): \([0-9a-f]+\)', lines[n]):
            last_instruction_line = n
            last_instruction = int(match[1])
            break
    # A new body can fail argument preparation before its first instruction.
    # Its banner is not an error, and the preceding body's PC is not its PC.
    for n in range(len(lines) - 1, last_instruction_line, -1):
        if lines[n].lstrip().startswith('Validating '):
            last_instruction_line, last_instruction = n, None
            break
    pattern = DIAGNOSTIC
    # An option note is an ADMISSION record: the verifier accepted a use under
    # one of the relaxations approved on 2026-10-25 (docs/design/verifier-scope.md).
    # A body that fell to trusted later in the same log fell for the later line.
    # Its own symbol name can contain "invalid" (d_invalidate), so the note is
    # excluded by its shape, not by the words inside the name.
    tail = lines[last_instruction_line + 1:]
    found = None
    for line in tail:
        if line.lstrip().startswith((';', 'libbpf: elf: skipping')): continue
        # The kernel labels policy denials explicitly, including call edges
        # whose target is printed without any generic error wording.
        if (line.strip().startswith('safe policy: ') or
                (pattern.search(line) and not re.match(r'^\s*\d+:', line) and not ADMISSION.search(line))):
            found = line.strip()
    if found is not None:
        return found, last_instruction
    if last_instruction is not None:
        opcode = re.match(r'^\s*\d+: \(([0-9a-f]+)\)',lines[last_instruction_line])
        kind = 'memory store' if opcode and int(opcode[1],16) & 7 in {2,3} else 'instruction'
        return 'no terminating verifier diagnostic (last instruction: '+kind+')', last_instruction
    return message('\n'.join(tail)) or 'no terminating verifier diagnostic', None


def pointer_origin(text, regno, instruction):
    """Trace observed copies/spills; report unknown when a definition is absent."""
    lines = text.splitlines()
    stops = [i for i, line in enumerate(lines)
             if re.match(rf'^\s*{instruction}: \([0-9a-f]+\)', line)]
    if not stops:
        return dict(origin='unknown', origin_evidence='failed instruction absent')
    regs, stack, frames, states = {}, {}, [], {}
    owner, pending, location = '', None, ''
    def fact(kind, index='', evidence='', **extra):
        return dict(origin=kind, origin_owner=owner, origin_instruction=index,
                    origin_evidence=evidence, source_location=location, **extra)
    def unknown():
        return fact('unknown', evidence='definition not observed')
    for line in lines[:stops[-1]]:
        valid = re.match(r'Validating (.*?)\(\) func#\d+', line)
        if valid:
            owner = valid[1]; stack = {}; frames = []; pending = None
            regs = {i: fact('entry_argument', evidence=f'R{i} at validation entry', source_argument=i,
                            source_argument_owner=owner) for i in range(1, 6)}
            states = {}
            regs[10] = fact('stack_address', offset=0)
            continue
        if line.startswith(';'):
            location = line.strip('; ')
        callee = re.search(r"Checking func#\d+ \('(.*?)'\) in caller context", line)
        if callee and pending:
            pending['owner'] = callee[1]
        if line.strip() == 'callee:' and pending:
            frames.append((regs, stack, owner, pending))
            owner = pending.get('owner', 'unidentified callee')
            regs = dict(pending['arguments']); stack = {}; regs[10] = fact('stack_address', offset=0)
            pending = None
            continue
        if line.startswith('to caller at ') and frames:
            regs, stack, owner, pending = frames.pop()
            continue
        before = dict(states)
        observed = {int(r): value for r, value in re.findall(r'\bR(\d+)(?:_w)?=([^\s;]+)', line)}
        states.update(observed)
        match = re.match(r'^\s*(\d+): \(([0-9a-f]+)\) (.*)', line)
        if not match:
            continue
        index, code, operation = int(match[1]), int(match[2], 16), match[3].split(';', 1)[0].strip()
        if operation.startswith('call '):
            pending = dict(arguments={i: regs.get(i, unknown()) for i in range(1, 6)}, owner=operation[5:])
            for i in range(6):
                regs[i] = fact('call_result' if i in (0, 3) else 'unknown', index, operation)
                states[i] = observed.get(i, 'unknown')
            continue
        store = re.match(r'\*\(u(\d+) \*\)\(r(\d+) ([+-])\s*(\d+)\) = (.*)', operation)
        if store:
            width, base, sign, off, value = store.groups(); width = int(width)//8
            address = regs.get(int(base), {})
            if address.get('origin') == 'stack_address':
                off = address['offset'] + int(off)*(1 if sign == '+' else -1)
                for key in list(stack):
                    if key[0] < off + width and off < key[0] + key[1]:
                        del stack[key]
                source = re.fullmatch(r'r(\d+)', value.strip())
                if source and width == 8:
                    stack[off, width] = dict(regs.get(int(source[1]), unknown()))
            continue
        move = re.match(r'r(\d+) = r(\d+)$', operation)
        if move:
            regs[int(move[1])] = dict(regs.get(int(move[2]), unknown()))
            if int(move[1]) not in observed:
                states[int(move[1])] = before.get(int(move[2]), 'unknown')
            continue
        immediate = re.fullmatch(r'[rw](\d+) = (-?(?:0x[0-9a-f]+|\d+))(?: ll)?', operation)
        if immediate:
            regs[int(immediate[1])] = fact('immediate', index, operation,
                                          value=int(immediate[2], 0), opcode=code)
            states[int(immediate[1])] = observed.get(int(immediate[1]), 'scalar')
            continue
        load = re.match(r'[rw](\d+) = \*\(u(\d+) \*\)\(r(\d+) ([+-])\s*(\d+)\)', operation)
        if load:
            dest, width, base, sign, off = load.groups(); address = regs.get(int(base), {})
            offset = int(off)*(1 if sign == '+' else -1)
            if address.get('origin') == 'stack_address':
                value = stack.get((address['offset'] + offset, int(width)//8), unknown())
            else:
                value = fact('field_load', index, operation, base_register=int(base), field_offset=offset,
                             base_register_type=before.get(int(base), observed.get(int(base), 'unknown')),
                             base_source_argument=address.get('source_argument', ''),
                             base_source_argument_owner=address.get('source_argument_owner', ''),
                             field_width_bits=int(width))
            regs[int(dest)] = dict(value)
            states[int(dest)] = observed.get(int(dest), 'scalar')
            continue
        arithmetic = re.match(r'r(\d+) ([+-])= (-?\d+)$', operation)
        if arithmetic:
            dest, sign, value = arithmetic.groups(); value = int(value)*(1 if sign == '+' else -1)
            old = regs.get(int(dest), unknown())
            if old.get('origin') == 'stack_address':
                regs[int(dest)] = dict(old, offset=old['offset'] + value)
            continue
        # The log prints both operands after an indexed address addition.
        # The unchanged source identifies which side supplied the buffer.
        add = re.fullmatch(r'r(\d+) \+= r(\d+)', operation)
        if add:
            dest, src = map(int, add.groups())
            operand = observed.get(src, '')
            if observed.get(dest, '').startswith('mem('):
                if operand.startswith('mem('):
                    regs[dest] = dict(regs.get(src, unknown()))
                    continue
                if before.get(dest, '').startswith('mem(') and re.fullmatch(r'-?\d+', operand):
                    continue
        dest = re.match(r'[rw](\d+) (?:=|[+*/&|^<>-]+=)', operation)
        if dest:
            regs[int(dest[1])] = fact('unknown', index, operation)
            states[int(dest[1])] = observed.get(int(dest[1]), 'unknown')
    result = dict(regs.get(regno, unknown()))
    result['failure_owner'] = owner
    return result


def exported_code_bytes(baseline):
    """Retained x86 section bytes; missing artifacts remain explicit."""
    from collections import Counter
    from pathlib import Path
    from tools.aot.elf import ELF
    code = Counter(); missing = []
    for row in baseline:
        if not row.get('object'):
            missing.append(row['function']); continue
        path = Path(row['object'])
        if not path.is_file():
            missing.append(str(path)); continue
        image = ELF(path, load_symbols=False, load_data=False)
        size = sum(section.header[5] for section in image.sections if section.header[2] & 4)
        entry = path.name.endswith('-0.o')
        code['including_private_copies'] += size
        if entry:
            code['entry_bodies'] += size
        if row['tier'] == 'verified':
            code['verified_including_private_copies'] += size
            if entry:
                code['verified_entry_bodies'] += size
    return dict(code), missing


def origin_batch(path):
    """Read one independent census batch; return small records, not raw logs."""
    import json
    from tools.common import read_packed_json
    rows = read_packed_json(path) if str(path).endswith('.gz') else json.loads(path.read_text())
    classified = []
    for row in rows:
        if row['status'] != 'rejected' or row['first_error_class'] not in ('pointer_provenance', 'memory_bounds'):
            continue
        diagnostic = row['first_diagnostic']
        match = re.match(r'R(\d+)\b', diagnostic)
        if diagnostic.startswith('invalid access to memory, mem_size='):
            # Only the continuation of the terminating diagnostic names
            # the register. Earlier paths can fail on a different operand.
            log = row['diagnostic'].partition('\nverification time ')[0].rstrip()
            tail = log.rsplit('\n', 2)
            if len(tail) >= 2 and tail[-2].strip() == diagnostic:
                match = re.fullmatch(r'R(\d+) (?:min|max) value is outside of the allowed memory range',
                                     tail[-1].strip())
        if not match:
            continue
        origin = pointer_origin(row['diagnostic'], int(match[1]), row['instruction'])
        classified.append(dict(**{key: row[key] for key in
            ('object', 'program', 'function', 'bodies', 'native_sequence', 'instruction', 'first_diagnostic')},
            failed_register=int(match[1]), **origin))
    return classified, [{key: value for key, value in row.items() if key != 'diagnostic'}
                        for row in rows]


def field_type_groups(rows, model):
    """Join observed loads to the existing C++ BTF model; never infer capability."""
    import json
    from collections import Counter
    layouts = model['type_versions']
    functions = model['functions']
    selected = [row for row in rows if row['origin'] == 'field_load']
    def record_name(shape):
        if not shape.startswith('ptr(') or not shape.endswith(')'):
            return None
        shape = shape[4:-1]
        # The BTF model keeps named typedefs and anonymous qualifiers around
        # the record. Strip only those layers, never another pointer/array.
        while True:
            wrapper = re.fullmatch(r'(?:const|volatile|restrict)(?: \(anon\))?\((.*)\)|'
                                   r'typedef [\w.]+\((.*)\)', shape)
            if not wrapper:
                break
            shape = next(value for value in wrapper.groups() if value is not None)
        match = re.fullmatch(r'(?:struct|union) ([\w.]+)', shape)
        return match[1] if match else None
    def at_offset(fields, offset):
        found = set()
        for name, shape, bits, width in fields:
            if bits == offset:
                found.add((name, shape))
            if shape.startswith('['):
                nested = json.loads(shape)
                if len(nested) == 4 and isinstance(nested[3], list):
                    found.update((name+'.'+member, typ) for member, typ in
                                 at_offset(nested[3], offset-bits))
        return found
    for row in selected:
        raw = row.get('base_register_type', 'unknown')
        base = re.sub(r'\(.*', '', raw)
        names = set()
        if 'ptr_' in base:
            names.add(base.split('ptr_', 1)[1].removeprefix('or_null_'))
        argument = row.get('base_source_argument')
        owner = row.get('base_source_argument_owner')
        if argument and not names:
            for function in functions.get(owner, []):
                prototype = json.loads(function['canonical_prototype'])
                if prototype[0] == 'fn' and int(argument) <= len(prototype[2]):
                    name = record_name(prototype[2][int(argument)-1])
                    if name:
                        names.add(name)
        offset = int(row['field_offset'])*8
        displaced = re.search(r'\boff=(-?\d+)', raw)
        if displaced:
            offset += int(displaced[1])*8
        fields = set()
        for name in names:
            for layout in layouts.get(name, []):
                fields.update(at_offset(layout['fields'], offset))
        row['base_register_class'] = base
        row['base_btf_type'] = '|'.join(sorted(names)) or 'unresolved'
        row['field_btf_type'] = '|'.join(sorted({typ for _, typ in fields})) or 'unresolved'
        row['field_btf_name'] = '|'.join(sorted({name for name, _ in fields}))
    counts = Counter((row['base_register_class'], row['base_btf_type'], row['field_btf_type'])
                     for row in selected)
    groups = [dict(base_register_type=base, base_btf_type=record, field_btf_type=field,
                   definitions=count) for (base, record, field), count in counts.most_common()]
    return selected, groups


def census_origins(census, output, export_manifest, btf_report=None):
    """Classify retained refusals; neither load programs nor change tier decisions."""
    import json
    from collections import Counter
    from concurrent.futures import ProcessPoolExecutor
    from multiprocessing import get_context
    import os
    from pathlib import Path
    from tools.aot.census_export import target_function_rows
    batches = sorted(census.glob('batch-*/objects/verifications.json'))
    # Normal censuses already retain independent batch records. Parse and
    # trace them on workers, avoiding a single-core pass over the joined log.
    inputs = batches or next((p for p in (census/'diagnostics.json', census/'diagnostics.json.gz') if p.is_file()), census/'diagnostics.json')
    with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 8, len(inputs)),
                             mp_context=get_context('spawn')) as pool:
        results = list(pool.map(origin_batch, inputs))
    classified = [row for origins, _ in results for row in origins]
    rows = [row for _, entries in results for row in entries]
    baseline = json.loads(export_manifest.read_text())
    targets = target_function_rows(rows, baseline)
    names = {row['function'] for row in targets}
    for row in classified:
        row['target'] = row['function'] in names
    output.mkdir(parents=True, exist_ok=True)
    if btf_report:
        selected, groups = field_type_groups(classified, json.loads(btf_report.read_text()))
        from tools.aot.link import write_tiers
        write_tiers(output/'field-type-groups.csv', groups,
                    fieldnames=['base_register_type', 'base_btf_type', 'field_btf_type', 'definitions'])
        write_tiers(output/'field-loads.csv', selected,
                    fieldnames=sorted({key for row in selected for key in row}))
    (output/'origins.json').write_text(json.dumps(classified, indent=2)+'\n')
    fields = sorted({key for row in classified for key in row})
    from tools.aot.link import write_tiers
    for name, values in [('origins.csv', classified), ('target-origins.csv', [row for row in classified if row['target']])]:
        write_tiers(output/name, values, fieldnames=fields)
    code, missing = exported_code_bytes(baseline)
    receipt = dict(census=str(census), export_manifest=str(export_manifest),
        verified_targets=len({row['function'] for row in targets if row['census_status'] == 'verified'}),
        target_functions=len(names), verified_entries=sum(row['status'] == 'verified' for row in rows),
        entries=len(rows), verified_bodies=sum(row['bodies'] for row in rows if row['status'] == 'verified'),
        bodies=sum(row['bodies'] for row in rows), body_note='includes private subprogram copies',
        origins=dict(Counter(row['origin'] for row in classified)),
        target_origins=dict(Counter(row['origin'] for row in classified if row['target'])),
        code_bytes=dict(code), code_definition='retained AOT ELF executable sections, x86 bytes; entry files versus all exported copies',
        missing_exported_objects=missing, scope='diagnostic origin observations, not a pointer proof or admission relaxation')
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--export-manifest', type=Path, required=True)
    parser.add_argument('--btf-report', type=Path)
    args = parser.parse_args()
    census_origins(args.census, args.output, args.export_manifest, args.btf_report)
