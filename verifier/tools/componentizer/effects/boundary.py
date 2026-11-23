"""Source-derived return views and necessary protocol-order observations.

Contracts are external data, sourced from the original function's source and
retained BTF/normalized locations. These checks report abstract CFG witnesses;
they neither establish concrete path feasibility nor authorize publication.
"""
from verifier.tools.componentizer.effects.bytecode import guards, successors, unwrap, size_of, value_term
import re


def source_store_witnesses(program, lines, snapshots, side):
    """Unique direct assignments matched by BTF argument, fields and literal.

    This is a narrow semantic source anchor, independent of shifted debug
    line numbers. It grants no new site/field permission or functional proof.
    Ambiguous fields, aliases, expressions and multiple writes remain open.
    """
    witnesses = []
    root_function = program.get('origin',{}).get('function')
    assignment = re.compile(r'\s*([A-Za-z_]\w*)\s*->\s*([A-Za-z_]\w*(?:\s*\.\s*[A-Za-z_]\w*)*)\s*=\s*(-?(?:0[xX][0-9a-fA-F]+|[0-9]+))[uUlL]*\s*;\s*')
    def signature(text):
        match = assignment.fullmatch(text)
        return (match[1],tuple(field.strip() for field in match[2].split('.')),
                int(match[3],16 if match[3].lstrip('-').lower().startswith('0x') else 10)) if match else None
    executed = {(row['function'],row['instruction']) for row in program.get('reached_sources',[])}
    for source in lines:
        if source['side'] != side or not root_function or not re.search(r'\b'+re.escape(root_function)+r'\s*\(',source.get('scope','')):
            continue
        key = signature(source['source'])
        if not key or sum(signature(line)==key for line in snapshots.get(source['file'],'').splitlines()) != 1:
            continue
        parameter, fields, literal = key
        candidates = []
        for write in program.get('writes',[]):
            path, term = write.get('field_path') or [], write.get('operation_term')
            if write['function'] != root_function or not path or path[0][0] != 'argument' or not term or term[0] != 'constant' or term[1] != literal:
                continue
            names = program.get('parameter_names',{}).get(write['function'],[])
            number = path[0][1]
            if number > len(names) or names[number-1] != parameter or any(len(field)!=4 for field in path[1:]):
                continue
            if len(path)<2 or (write.get('access_width') or 0)*8 != path[-1][3]:
                continue  # A partial byte store does not implement a full C assignment.
            if tuple(field[1] for field in path[1:]) == fields and (write['function'],write['instruction']) in executed:
                candidates.append(write)
        if len(candidates) == 1:
            witnesses.append(dict(source, instruction=candidates[0]['instruction'],function=candidates[0]['function'],
                                  mapping='unique BTF argument/field chain and literal store, actually visited'))
    return witnesses


def return_root(value):
    if value is None:
        return None
    if value[0] == 'return':
        return value, 0
    if value[0] == 'alu' and value[1] == 7 and value[2] in (0, 0x10) and value[4][0] == 'constant':
        root = return_root(value[3])
        if root:
            return root[0], root[1] + value[4][1] * (1 if value[2] == 0 else -1)
    return None


def zero_fact(op, taken):
    if op == 0x10:
        return 'zero' if taken else 'nonzero'
    if op == 0x50:
        return 'nonzero' if taken else 'zero'
    return None


def requirements(root, conditions, schema):
    established = set()
    for _, op, left, right, taken in conditions:
        if right == ('constant', 0) and left == root and zero_fact(op, taken) == 'nonzero':
            established.add('nonnull')
        for value in schema.get('exclude_values', []):
            if left == root and right == ('constant', value) and zero_fact(op, taken) == 'nonzero':
                established.add('exclude:' + str(value))
        if op == 0x40 and left == root and right == ('constant', schema.get('tag_mask', 1)) and not taken:
            established.add('tag_clear')
        if (isinstance(left, tuple) and len(left) == 5 and left[:3] in (('alu', 7, 0x50), ('alu', 4, 0x50))
                and left[3] == root and left[4] == ('constant', schema.get('tag_mask', 1))
                and right == ('constant', 0) and zero_fact(op, taken) == 'zero'):
            established.add('tag_clear')
    required = {'nonnull', 'tag_clear'} | {'exclude:' + str(v) for v in schema.get('exclude_values', [])}
    return sorted(required - established)


def promoted_fields(types, ident, base=0, seen=()):
    ident = unwrap(types, ident)
    if ident in seen:
        return []
    row = types.get(ident, {})
    fields = []
    for field in row.get('fields', []):
        offset = base + field['offset_bits']
        if not field['name']:
            fields.extend(promoted_fields(types, field['type'], offset, seen + (ident,)))
        else:
            bits = field.get('bitfield_size') or (size_of(types, field['type']) or 0) * 8
            fields.append((field['name'], offset, bits))
    return fields


def observe(function, analysis, table, schema_types):
    """Attempted typed views and source-annotated events, with their premises."""
    views, events = [], []
    for pc, insn in analysis['instructions'].items():
        if pc not in analysis['states']:
            continue
        previous = [line for line in function['lines'] if line['instruction'] <= pc]
        source = previous[-1] if previous else None
        registers = analysis['states'][pc][1]
        target = function['calls'].get(pc)
        if target:
            for template in table.get('event_templates', []):
                if template.get('callee') != target:
                    continue
                if template.get('initial_source') and source and source['source'].strip() == template['initial_source']:
                    events.append(dict(instruction=pc, kind='initial_lookup', source=source, contract=template['id']))
                else:
                    events.append(dict(instruction=pc, kind=template['kind'], source=source, contract=template['id']))
        for template in table.get('event_templates', []):
            selector = template.get('source')
            if (selector and source and source.get('correspondence') == 'kernel normalized linfo observation'
                    and source['file'] == selector['file']
                    and source['source'].strip().rstrip('{').rstrip() == selector['expression']
                    and insn.code in template.get('opcodes', [])):
                events.append(dict(instruction=pc, kind=template['kind'], source=source, contract=template['id'],
                    boundary='source-annotated comparison in the observed normalized listing; inlined lookup memory effects remain separate'))
        cls = insn.code & 7
        if cls not in (1, 2, 3) or insn.code & 0xe0 not in (0x60, 0xc0):
            continue
        base = registers[insn.src if cls == 1 else insn.dst]
        root = return_root(base)
        for view in table.get('return_views', []):
            if not root or root[0][1] != view['callee']:
                continue
            term = value_term(root[0], function['types'], function['function'])
            conditions, complete = guards(analysis, pc, function['types'], function['function'])
            missing = requirements(term, conditions, view) if term is not None else ['return provenance']
            records = [ident for ident, typ in schema_types.items() if typ['kind'] in (4, 5) and typ['name'] == view['type']]
            offset = root[1] + insn.off
            fields = promoted_fields(schema_types, records[0]) if len(records) == 1 else []
            selected = [field for field in fields if field[1] <= offset * 8 and (offset + insn.width) * 8 <= field[1] + field[2]]
            if selected:
                narrowest = min(field[2] for field in selected)
                selected = [field for field in selected if field[2] == narrowest]
            item = dict(instruction=pc, function=function['function'], source=source, contract=view['id'],
                field_path=[('return_view', view['callee'], term), ('type', view['type']),
                            ('fields', tuple(selected)), ('bytes', offset, insn.width)],
                guards=conditions, guards_complete=complete, missing=missing,
                status='rejected' if missing else 'conditional_view' if selected else 'open',
                boundary='necessary declared return-view conditions; abstract guards, not a concrete execution proof')
            views.append(item)
            for template in table.get('event_templates', []):
                if (template.get('view') == view['id'] and template.get('opcode') == insn.code
                        and template.get('immediate') == insn.imm and template.get('field') in [field[0] for field in selected]):
                    # The attempt precedes every successful acquisition. It
                    # supplies a necessary ordering check, not success/pairing.
                    events.append(dict(instruction=pc, kind=template['kind'], source=source, contract=template['id']))
    return views, events


def order_witness(analysis, events):
    by_pc = {}
    for event in events:
        by_pc.setdefault(event['instruction'], []).append(event)
    todo, seen = [(min(analysis['states']), False, [])], set()
    while todo:
        pc, attempted, path = todo.pop()
        if pc not in analysis['states'] or (pc, attempted) in seen:
            continue
        seen.add((pc, attempted))
        for event in by_pc.get(pc, []):
            if event['kind'] == 'initial_lookup':
                attempted = False
            elif event['kind'] == 'acquire_attempt':
                attempted = True
            elif event['kind'] == 'confirm_lookup' and not attempted:
                return dict(event=event, path=path + [pc],
                    reason='annotated confirmation is reachable before even attempting reference acquisition',
                    boundary='necessary source-contract order on abstract CFG; concrete feasibility/success/pairing remain separate')
        todo.extend((child, attempted, path + [pc]) for child in successors(analysis['instructions'][pc]))
    return None
