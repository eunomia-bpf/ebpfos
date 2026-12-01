"""Manual stored-code-address evidence survey; no loading or admission.

Reuse the ELF, BTF line and BPF instruction readers on retained runtime objects.
This is an ELF cross-check, not a substitute for missing source IR or a complete
escape analysis. A materialization with no supported sink remains explicit.
"""
import argparse
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import io
import json
import os
from pathlib import Path
import struct
import tarfile

from tools.aot.elf import ELF, btf_extensions
from verifier.tools.componentizer.effects.bytecode import decode


def survey_ir(item):
    """Read LLVM's actual use lists; report non-callee uses, without alias inference."""
    import ctypes as C
    ordinal, logical, targets, output, library = item[:5]
    follow_transports = bool(item[5]) if len(item)>5 else False
    path = Path(logical)
    retained = path if path.exists() else Path(str(path) + '.zst')
    result = dict(module=ordinal, logical_ir=logical, retained_ir=str(retained),
                  targets=';'.join(targets), functions=0, definitions=0,
                  direct_callee_uses=0, noncallee_uses=0, error='')
    context = module = buffer = transport_stream = None
    try:
        llvm = C.CDLL(library)
        def api(name, returns, *arguments):
            function = getattr(llvm, name)
            function.restype, function.argtypes = returns, arguments
            return function
        P, U, N = C.c_void_p, C.c_uint, C.c_size_t
        context_new = api('LLVMContextCreate', P)
        context_free = api('LLVMContextDispose', None, P)
        buffer_new = api('LLVMCreateMemoryBufferWithMemoryRangeCopy', P, P, N, C.c_char_p)
        buffer_free = api('LLVMDisposeMemoryBuffer', None, P)
        parse = api('LLVMParseBitcodeInContext2', C.c_int, P, P, C.POINTER(P))
        module_free = api('LLVMDisposeModule', None, P)
        first = api('LLVMGetFirstFunction', P, P)
        next_function = api('LLVMGetNextFunction', P, P)
        value_name = api('LLVMGetValueName2', P, P, C.POINTER(N))
        declaration = api('LLVMIsDeclaration', C.c_int, P)
        first_use = api('LLVMGetFirstUse', P, P)
        next_use = api('LLVMGetNextUse', P, P)
        user_of = api('LLVMGetUser', P, P)
        operands = api('LLVMGetNumOperands', C.c_int, P)
        operand_use = api('LLVMGetOperandUse', P, P, U)
        value_kind = api('LLVMGetValueKind', U, P)
        instruction = api('LLVMIsAInstruction', P, P)
        opcode = api('LLVMGetInstructionOpcode', U, P)
        parent_block = api('LLVMGetInstructionParent', P, P)
        parent_function = api('LLVMGetBasicBlockParent', P, P)
        call = api('LLVMIsACallInst', P, P)
        invoke = api('LLVMIsAInvokeInst', P, P)
        callbr = api('LLVMIsACallBrInst', P, P)
        called_value = api('LLVMGetCalledValue', P, P)
        print_value = api('LLVMPrintValueToString', P, P)
        message_free = api('LLVMDisposeMessage', None, P)
        section_of = api('LLVMGetSection', C.c_char_p, P)
        def name(value):
            length = N()
            address = value_name(value, C.byref(length))
            return C.string_at(address, length.value).decode(errors='replace')
        data = retained.read_bytes()
        if retained.suffix == '.zst':
            # Use the installed library, as the retained-output reader does;
            # keep the original compressed file in place.
            zstd = C.CDLL('libzstd.so.1')
            zstd.ZSTD_getFrameContentSize.argtypes = [P, N]
            zstd.ZSTD_getFrameContentSize.restype = C.c_ulonglong
            zstd.ZSTD_decompress.argtypes = [P, N, P, N]
            zstd.ZSTD_decompress.restype = N
            zstd.ZSTD_isError.argtypes = [N]
            zstd.ZSTD_isError.restype = U
            decoded = C.create_string_buffer(zstd.ZSTD_getFrameContentSize(data, len(data)))
            written = zstd.ZSTD_decompress(decoded, len(decoded), data, len(data))
            if zstd.ZSTD_isError(written):
                raise ValueError('libzstd could not decode retained bitcode')
            data = decoded.raw[:written]
        result['retained_bytes'] = retained.stat().st_size
        result['bitcode_bytes'] = len(data)
        context = context_new()
        buffer = buffer_new(data, len(data), str(retained).encode())
        parsed = P()
        if parse(context, buffer, C.byref(parsed)):
            raise ValueError('LLVM could not parse retained bitcode')
        module = parsed.value
        function = first(module)
        transport_stream = None
        node_ids, graph_edges, terminal_counts = {}, set(), {}
        def node(value):
            if value in node_ids:
                return node_ids[value]
            identity = len(node_ids)
            node_ids[value] = identity
            kind, is_instruction = value_kind(value), bool(instruction(value))
            row = dict(record='node', node=identity, value_kind=kind, name=name(value),
                       opcode=opcode(value) if is_instruction else None,
                       containing_function=name(parent_function(parent_block(value))) if is_instruction else '')
            # Printing a Function value would print its whole body. Its symbol
            # and declaration flag suffice to identify a graph root here.
            if kind==5:
                row['declaration'] = bool(declaration(value))
            else:
                printed = print_value(value)
                try:
                    row['ir'] = C.string_at(printed).decode(errors='replace')
                finally:
                    message_free(printed)
            if kind==8:
                row['section'] = (section_of(value) or b'').decode(errors='replace')
            transport_stream.write(json.dumps(row)+'\n')
            return identity
        def follow(function):
            root = node(function)
            pending, visited = [(function, [root])], set()
            while pending:
                value, path_nodes = pending.pop()
                if value in visited:
                    continue
                visited.add(value)
                use, found_users = first_use(value), False
                while use:
                    user = user_of(use)
                    indices = [i for i in range(operands(user)) if operand_use(user, i)==use]
                    is_call = bool(call(user) or invoke(user) or callbr(user))
                    is_callee = is_call and called_value(user)==value and indices==[operands(user)-1]
                    if value==function and is_callee:
                        use = next_use(use)
                        continue
                    found_users = True
                    user_node = node(user)
                    edge = (node(value), user_node, tuple(indices))
                    if edge not in graph_edges:
                        graph_edges.add(edge)
                        transport_stream.write(json.dumps(dict(record='edge', source=edge[0],
                            user=user_node, operand_indices=indices))+'\n')
                    kind, op = value_kind(user), opcode(user) if instruction(user) else None
                    # This is explicit SSA/constant use reachability. Loads,
                    # call internals and memory aliases are not traversed.
                    transparent = kind in (6,10,11,12,13) or (
                        kind==24 and (op in (30,31,32,39,40,41,44,60,68) or
                                      op==46 and all(i in (1,2) for i in indices) or
                                      op==29 and indices==[0]))
                    path = path_nodes+[user_node]
                    if transparent:
                        pending.append((user,path))
                    else:
                        terminal = ('global_initializer' if kind==8 else
                                    'store_value' if op==28 and indices==[0] else
                                    'store_destination' if op==28 else
                                    'call_callee' if is_callee else
                                    'call_argument' if is_call else
                                    'other_user')
                        terminal_counts[terminal] = terminal_counts.get(terminal,0)+1
                        transport_stream.write(json.dumps(dict(record='terminal',root=root,
                            callback=name(function),declaration=bool(declaration(function)),
                            terminal=terminal,node=user_node,operand_indices=indices,path=path))+'\n')
                    use = next_use(use)
                if value!=function and not found_users:
                    terminal_counts['unconsumed_value'] = terminal_counts.get('unconsumed_value',0)+1
                    transport_stream.write(json.dumps(dict(record='terminal',root=root,
                        callback=name(function),declaration=bool(declaration(function)),
                        terminal='unconsumed_value',node=node(value),operand_indices=[],path=path_nodes))+'\n')
        if follow_transports:
            transport_stream = gzip.open(Path(output)/f'ir-{ordinal:04d}-transports.jsonl.gz','wt')
        with gzip.open(Path(output)/f'ir-{ordinal:04d}-uses.jsonl.gz', 'wt') as stream:
            while function:
                symbol = name(function)
                if not symbol.startswith('llvm.'):
                    result['functions'] += 1
                    result['definitions'] += not declaration(function)
                    use = first_use(function)
                    while use:
                        user = user_of(use)
                        indices = [i for i in range(operands(user)) if operand_use(user, i) == use]
                        is_call = bool(call(user) or invoke(user) or callbr(user))
                        if is_call and called_value(user) == function and indices == [operands(user)-1]:
                            result['direct_callee_uses'] += 1
                        else:
                            is_instruction = bool(instruction(user))
                            printed = print_value(user)
                            try:
                                text = C.string_at(printed).decode(errors='replace')
                            finally:
                                message_free(printed)
                            row = dict(callback=symbol, declaration=bool(declaration(function)),
                                user_value_kind=value_kind(user), operand_indices=indices,
                                opcode=opcode(user) if is_instruction else None,
                                storing_function=name(parent_function(parent_block(user))) if is_instruction else '',
                                user_ir=text)
                            stream.write(json.dumps(row)+'\n')
                            result['noncallee_uses'] += 1
                        use = next_use(use)
                    if follow_transports:
                        follow(function)
                function = next_function(function)
        if transport_stream:
            transport_stream.close()
            result.update(transport_nodes=len(node_ids),transport_edges=len(graph_edges),
                          transport_terminals=terminal_counts)
    except Exception as error:
        result['error'] = str(error)
    finally:
        if transport_stream and not transport_stream.closed: transport_stream.close()
        if module: module_free(module)
        if buffer: buffer_free(buffer)
        if context: context_free(context)
    return result


def ir_inventory(args):
    entries = json.loads(args.ir_entries.read_text())
    modules = {}
    for entry in entries:
        if args.ir_target and entry['target'] not in args.ir_target:
            continue
        modules.setdefault(entry['load_ir'], []).append(entry['target'])
    if args.dry_run:
        retained = [Path(p) if Path(p).exists() else Path(p+'.zst') for p in modules]
        print(json.dumps(dict(modules=len(modules), targets=sum(map(len, modules.values())),
            available=sum(p.is_file() for p in retained), library=str(args.llvm_library),
            out=str(args.out), compilation=False, guest=False, report_only=True)))
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    work = [(i, path, targets, str(args.out), str(args.llvm_library), args.ir_follow_transports)
            for i, (path, targets) in enumerate(sorted(modules.items()))]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(survey_ir, work))
    with (args.out/'ir-modules.csv').open('w', newline='') as stream:
        fields = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(modules=len(rows), modules_with_errors=sum(bool(r['error']) for r in rows),
        totals={key: sum(r.get(key, 0) for r in rows) for key in
                ('functions', 'definitions', 'direct_callee_uses', 'noncallee_uses')},
        scope='LLVM first-use-list records, including raw constant/alias users; no complete escape/alias or lifetime proof',
        guest=False, compilation=dict(CC=0, LD=0, AR=0))
    if args.ir_follow_transports:
        summary['transport_totals'] = {key:sum(r.get(key,0) for r in rows)
                                       for key in ('transport_nodes','transport_edges')}
        summary['transport_terminal_kinds'] = {key:sum(r.get('transport_terminals',{}).get(key,0) for r in rows)
            for key in sorted({k for r in rows for k in r.get('transport_terminals',{})})}
        summary['transport_scope'] = 'Explicit constant/alias and SSA derivation paths; global initializers and instruction consumers retained; no memory-alias, API, object-lifetime or execution proof'
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))
    return 0


def survey(data):
    image = ELF(data, machine=247)
    functions = list(image.functions())
    names = {i: image.symbol_name(s) for i, s in enumerate(image.symbols)}
    ext = next((s.data for s in image.sections if s.name == '.BTF.ext'), None)
    btf = next((s.data for s in image.sections if s.name == '.BTF'), b'')
    lines = {}
    for kind, label, records in btf_extensions(ext, btf) or []:
        if kind == 'line':
            lines[bytes.fromhex(label).decode()] = records
    relocs = {}
    for i, section in enumerate(image.sections):
        if section.header[1] in (4, 9):
            for row in image.relocation_entries(i):
                relocs[section.header[7], row[0]] = row

    def target(row, section):
        offset, info = row[:2]
        symbol = image.symbols[info >> 32]
        if symbol[1] & 15 == 2:
            return names[info >> 32]
        # Section-relative function addresses also occur in data relocations.
        if symbol[1] & 15 == 3:
            addend = row[2] if len(row) > 2 else (
                struct.unpack_from('<q', section.data, offset)[0]
                if not section.header[2] & 4 else
                struct.unpack_from('<i', section.data, offset + 4)[0])
            matches = [name for _, name, owner, at, _ in functions
                       if owner == image.symbol_sections[info >> 32] and at == addend]
            if len(matches) == 1:
                return matches[0]
        return None

    def location(section, at):
        rows = lines.get(section.name, [])
        index = bisect_right([r[0] for r in rows], at) - 1
        if index < 0:
            return dict(file='', line=0, source='')
        _, file, source, coordinate = rows[index]
        return dict(file=bytes.fromhex(file).decode(), line=coordinate >> 10,
                    source=bytes.fromhex(source).decode().strip())

    records = []
    for _, owner, section_id, start, size in functions:
        section = image.sections[section_id]
        instructions = decode(section.data[start:start + size])
        for pc, insn in instructions.items():
            relocation = relocs.get((section_id, start + pc * 8))
            callback = target(relocation, section) if relocation else None
            if insn.code != 0x18 or not callback:
                continue
            registers = {insn.dst}
            sinks = []
            for at, later in instructions.items():
                if at <= pc:
                    continue
                cls, op = later.code & 7, later.code & 0xf0
                if cls == 3 and later.code & 0xe0 == 0x60 and later.src in registers:
                    sinks.append(dict(sink='stack_store' if later.dst == 10 else 'memory_store',
                        instruction=at, destination=f'r{later.dst}{later.off:+d}',
                        field_offset=later.off, **location(section, start + at * 8)))
                if cls in (5, 6):
                    if op == 0x80:
                        arguments = sorted(registers & set(range(1, 6)))
                        if arguments:
                            call = relocs.get((section_id, start + at * 8))
                            callee = names.get(call[1] >> 32, '') if call else ''
                            sinks.append(dict(sink='call_argument', instruction=at,
                                destination=callee or 'unresolved_call', field_offset='',
                                arguments=arguments, **location(section, start + at * 8)))
                        registers -= {0, 1, 2, 3, 4, 5}
                        if not registers:
                            break
                        continue
                    # Keep control-flow ambiguity explicit; no path is guessed.
                    break
                if cls in (4, 7) and op == 0xb0 and later.code & 8:
                    if later.src in registers:
                        registers.add(later.dst)
                    else:
                        registers.discard(later.dst)
                elif cls in (0, 1, 4, 7):
                    registers.discard(later.dst)
                if not registers:
                    break
            if not sinks:
                sinks = [dict(sink='unresolved_materialization', instruction=pc,
                              destination='', field_offset='', **location(section, start + pc * 8))]
            for sink in sinks:
                records.append(dict(callback=callback, storing_function=owner,
                    section=section.name, materialization=pc, **sink))

    for (section_id, at), relocation in relocs.items():
        section = image.sections[section_id]
        if not section.header[2] & 2 or section.header[2] & 4:
            continue
        callback = target(relocation, section)
        if not callback:
            continue
        owners = [(names[i], s[4]) for i, s in enumerate(image.symbols)
                  if s[1] & 15 == 1 and image.symbol_sections[i] == section_id
                  and s[4] <= at < s[4] + s[5]]
        owner, base = owners[0] if len(owners) == 1 else (section.name, 0)
        records.append(dict(callback=callback, storing_function='(static initializer)',
            section=section.name, materialization='', sink='static_initializer',
            instruction=at, destination=owner, field_offset=at - base,
            file='', line=0, source=''))
    return records


def survey_object(item):
    name, packed = item
    try:
        return name, survey(gzip.decompress(packed) if packed[:2]==b'\x1f\x8b' else packed), ''
    except (ValueError, KeyError, IndexError, struct.error) as error:
        return name, [], str(error)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--parts', type=Path, nargs='+')
    inputs.add_argument('--package', type=Path, help='existing runtime package directory; no producer')
    inputs.add_argument('--retirement-run',type=Path,help='completed held-version guest run; read receipts/trace only')
    inputs.add_argument('--ir-entries',type=Path,help='retained entries.json; read original LLVM use lists only')
    parser.add_argument('--ir-target',action='append',help='read the retained module for this target only')
    parser.add_argument('--ir-follow-transports',action='store_true',
                        help='also report constant/alias and SSA use paths to terminal consumers; no loading')
    parser.add_argument('--llvm-library',type=Path,default=Path('/usr/lib/llvm-18/lib/libLLVM.so'))
    parser.add_argument('--stored-sites',type=Path,help='reviewed CSV for a completed retirement run')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=min(8, os.cpu_count() or 1))
    parser.add_argument('--annotations', type=Path, action='append',
                        help='Reviewed callback fields and Linux handoff contracts; data only')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    if args.ir_entries:
        return ir_inventory(args)
    if args.dry_run:
        print(json.dumps(dict(parts=list(map(str, args.parts or [])), package=str(args.package),
            retirement_run=str(args.retirement_run),stored_sites=str(args.stored_sites),out=str(args.out),
            report_only=True, compilation=False, guest=False, workers=args.workers)))
        return 0
    if args.retirement_run:
        from verifier.tools.componentizer.effects.receipts import retirement_run
        retirement_run(args.retirement_run,args.out,args.stored_sites)
        return 0
    objects = []
    archive_members, ir_members, operations = 0, [], []
    def operation_rows(data):
        for line, row in enumerate(data.decode().splitlines(), 1):
            fields = row.split('\t')
            if len(fields) >= 4:
                operations.append(dict(object=fields[0], table=fields[1],
                    field=fields[2], callback=fields[3], line=line))
    if args.package:
        files=json.loads((args.package/'files.json').read_text())
        plan=(args.package/'image.tsv').read_text().splitlines()
        for name in dict.fromkeys(row.split('\t')[0] for row in plan if row):
            objects.append((name,Path(files[name]).read_bytes()))
        path=args.package/'operations.tsv'
        if path.exists():operation_rows(path.read_bytes())
    else:
        data = b''.join(part.read_bytes() for part in args.parts)
        with tarfile.open(fileobj=io.BytesIO(data), mode='r|gz') as archive:
            for item in archive:
                archive_members += 1
                if item.name.endswith(('.bc', '.bc.zst', '.ll')):
                    ir_members.append(item.name)
                if Path(item.name).name.startswith('object-') and item.name.endswith('.o.gz'):
                    objects.append((item.name, archive.extractfile(item).read()))
                if item.name == './operations.tsv':
                    operation_rows(archive.extractfile(item).read())

    args.out.mkdir(parents=True, exist_ok=True)
    merged, errors = {}, []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for name, rows, error in pool.map(survey_object, objects):
            if error:
                errors.append(dict(object=name, error=error))
            for row in rows:
                key = json.dumps(row, sort_keys=True)
                merged.setdefault(key, dict(**row, objects=[]))['objects'].append(name)
    rows = sorted(merged.values(), key=lambda r: (r['storing_function'], r['callback'],
                                                r['section'], r['instruction']))
    fields = ['callback', 'storing_function', 'sink', 'section', 'materialization',
              'instruction', 'destination', 'field_offset', 'arguments', 'file',
              'line', 'source', 'objects']
    with (args.out / 'address-sites.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, 'objects': ';'.join(row['objects']),
                             'arguments': ';'.join(map(str, row.get('arguments', [])))})
    annotations = {'callbacks': {}, 'handoffs': {}}
    for path in args.annotations or []:
        reviewed=json.loads(path.read_text())
        for kind in annotations:annotations[kind].update(reviewed.get(kind,{}))
    stored = []
    for row in rows:
        if row['sink'] == 'memory_store':
            extra = annotations.get('callbacks', {}).get(row['callback'], {})
        elif row['sink'] == 'call_argument' and row['destination'] in annotations.get('handoffs', {}):
            extra = annotations['handoffs'][row['destination']]
        else:
            continue
        stored.append(dict(callback=row['callback'], storing_function=row['storing_function'],
            object_field=extra.get('object_field', 'unresolved'),
            callback_class=extra.get('class', 'unresolved'),
            evidence_kind='ELF direct store' if row['sink'] == 'memory_store' else 'ELF argument plus reviewed Linux handoff',
            file=row['file'], line=row['line'], source=row['source'],
            instruction=row['instruction'], destination=row['destination'],
            objects=';'.join(row['objects'])))
    for row in operations:
        stored.append(dict(callback=row['callback'], storing_function='(producer table binding)',
            object_field=row['table'] + '.' + row['field'], callback_class='operations_table',
            evidence_kind='retained operations.tsv; not an IR initializer scan', file='operations.tsv',
            line=row['line'], source='', instruction='', destination=row['table'], objects=row['object']))
    with (args.out / 'stored-callback-sites.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(stored[0]) if stored else ['callback'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(stored)
    summary = dict(report_only=True, package=str(args.package) if args.package else None, archive_members=archive_members,
        objects=len(objects), ir_members=ir_members, sites=len(rows), errors=errors,
        sinks={kind: sum(row['sink'] == kind for row in rows)
               for kind in sorted({row['sink'] for row in rows})},
        stored_sites=len(stored), stored_callbacks=len({row['callback'] for row in stored}),
        operations_table_bindings=len(operations),
        classes={kind: sum(row['callback_class'] == kind for row in stored)
                 for kind in sorted({row['callback_class'] for row in stored})},
        scope='ELF/BTF cross-check only; no all-IR or complete escape-analysis claim',
        compilation=dict(CC=0, LD=0, AR=0))
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
