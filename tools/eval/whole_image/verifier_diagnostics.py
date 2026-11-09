"""Stateless classification of retained verifier diagnostics; no load policy."""
import re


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
    if text.startswith('misaligned context access'):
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
    if text == 'native prototype cannot transfer a modeled reference':
        return 'ownership'
    if re.fullmatch(r'global function \S+ cannot call native code with modeled resources held', text.strip()):
        return 'native_call_context'
    if re.search(r'^kernel func \S+ requires RCU critical section protection\b',text):
        return 'program_context'
    if re.search(r'^R\d+ tried to subtract pointer from scalar\b',text):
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
    pattern = re.compile(r"native sequence requires|eBPFOS component context range crosses|Tracing programs must provide btf_id|invalid mem access|invalid access to|access beyond|type=.*expected=|invalid bpf_context|"
        r"not allowed|disallowed|prohibited|unsupported|unreleased reference|recursive call|infinite loop|back-edge|"
        r"too (?:many|large|complex)|out of bounds|not a scalar|exceeds|unbounded|must be|expected.*(?:type|pointer)|"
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
        r"^kernel btf_id\s*\d+ is not a function\b|"
        r"return value not void or scalar|replacement requires a scalar or void result|\bR\d+ !read_ok\b|invalid|cannot", re.I)
    tail = lines[last_instruction_line + 1:]
    for index, line in enumerate(tail):
        if line.lstrip().startswith((';', 'libbpf: elf: skipping')): continue
        # Statistics-only logs can omit every instruction. This optional
        # argument-tag note then remains before the actual later rejection.
        # Keep it when it is the only diagnostic; do not hide a real refusal.
        if re.match(r'^native function \S+ requires a complete memory contract$', line.strip()):
            if any(pattern.search(later) and not re.match(r'^native function \S+ requires a complete memory contract$', later.strip())
                   and not later.lstrip().startswith(';') and not re.match(r'^\s*\d+:', later)
                   for later in tail[index + 1:]):
                continue
        # The tracing model can refuse variadic arguments, then the Native
        # ABI model succeeds. A later diagnostic in this same verifier log
        # proves that the tracing-model note did not terminate the attempt.
        if re.match(r'^The function \S+ with variable args is unsupported\.$', line.strip()):
            if any(pattern.search(later) and not later.lstrip().startswith(';')
                   and not re.match(r'^\s*\d+:', later) for later in tail[index + 1:]):
                continue
        if re.match(r'^arg#\d+ type tag is not supported in static functions$', line.strip()):
            if any(pattern.search(later) and not re.match(r'^\s*\d+:', later)
                   and not re.match(r'^arg#\d+ type tag is not supported in static functions$', later.strip())
                   for later in tail[index + 1:]):
                continue
        # Native entry argument distillation can print an unavailable tracing
        # reference profile before continuing to its physical context check.
        # Preserve the note only when no later terminating diagnostic exists.
        if re.match(r'^arg#\d+ reference type\(.*\) size cannot be determined:', line.strip()):
            if any(pattern.search(later) and not later.lstrip().startswith(';')
                   and not re.match(r'^\s*\d+:', later) for later in tail[index + 1:]):
                continue
        if pattern.search(line) and not re.match(r'^\s*\d+:', line):
            return line.strip(), last_instruction
    if last_instruction is not None:
        opcode = re.match(r'^\s*\d+: \(([0-9a-f]+)\)',lines[last_instruction_line])
        kind = 'memory store' if opcode and int(opcode[1],16) & 7 in {2,3} else 'instruction'
        return 'no terminating verifier diagnostic (last instruction: '+kind+')', last_instruction
    return message('\n'.join(tail)) or 'no terminating verifier diagnostic', None
