"""Compose nominal source populations and opaque call users, without tier policy.

Parameter summaries are substituted at each call. A shared void-pointer helper
can belong to several layout publications; its callers never acquire one
another's types. These are source sites, not a snapshot of live allocations.
"""
from collections import defaultdict


def derive(documents):
    functions, records, storage = {}, {}, []
    global_stores, global_views = [], []
    direct = defaultdict(set)
    for document in documents:
        flow = document.get('source_flow')
        if flow is None:
            continue  # Older selected-user documents retain their explicit scope.
        if flow['schema'] != 1:
            raise ValueError('unknown source layout flow schema')
        for row in flow['functions']:
            previous = functions.setdefault(row['id'], row)
            if previous != row:
                raise ValueError('inconsistent configured source function: '+row['id'])
        for row in flow['records']:
            records[row['id']] = row
        storage.extend(flow['storage'])
        global_stores.extend(flow.get('global_stores', []))
        global_views.extend(flow.get('global_views', []))
        for record in document['records']:
            if 'id' in record:
                # The plugin emits the same nominal identity for source users.
                for user in record['users']:
                    direct[record['id']].add(user['id'] if 'id' in user else
                        (user['debug_file'], user['line'], user['name']))
    external = defaultdict(set)
    for key, row in functions.items():
        if row['external']:
            external[row['name']].add(key)

    def target(call):
        if call.get('callee') in functions:
            return call['callee']
        candidates = external[call.get('symbol')] if call.get('external') else set()
        return next(iter(candidates)) if len(candidates) == 1 else None

    calls = {key: {row['id']: row for row in function['calls']}
             for key, function in functions.items()}
    returns = {key: set() for key in functions}

    def resolve(key, tokens, seen=frozenset()):
        result = set()
        for token in tokens:
            if not token.startswith('c:'):
                result.add(token)
                continue
            call_id = token[2:]
            if call_id in seen:
                continue
            call = calls[key][call_id]
            callee = target(call)
            if callee is None:
                continue
            for value in returns[callee]:
                if value.startswith('p:'):
                    index = int(value[2:])
                    if index < len(call['arguments']):
                        result |= resolve(key, call['arguments'][index], seen | {call_id})
                else:
                    result.add(value)
        return result

    changed = True
    while changed:
        changed = False
        for key, row in functions.items():
            values = resolve(key, row['returns'])
            previous = len(returns[key]); returns[key] |= values
            changed |= previous != len(returns[key])

    bindings = {key: defaultdict(set) for key in functions}
    function_bindings = {key: defaultdict(set) for key in functions}
    function_slots = defaultdict(set)
    slots = defaultdict(set)
    parameter_views = {key: defaultdict(set) for key in functions}
    call_demands = {key: defaultdict(set) for key in functions}
    result_users = defaultdict(set)
    users = defaultdict(set)
    by_source = defaultdict(set)
    for key, row in functions.items():
        by_source[(row['debug_file'], row['line'], row['name'])].add(key)
    for record, identities in direct.items():
        for identity in identities:
            if isinstance(identity, str):
                if identity in functions:
                    users[record].add(identity)
            else:
                users[record] |= by_source[identity]

    def bound(key, tokens):
        result = set()
        for token in resolve(key, tokens):
            if token.startswith('t:'):
                result.add(token[2:])
            elif token.startswith('p:'):
                result |= bindings[key][int(token[2:])]
            elif token.startswith(('s:', 'g:')):
                result |= slots[token]
        return result

    def grow(destination, values):
        previous = len(destination); destination |= values
        return previous != len(destination)

    def function_values(key, tokens, *, parameters=False):
        values = set()
        for token in resolve(key, tokens):
            if token.startswith(('f:', 'e:')):
                values.add(token)
            elif token.startswith(('s:', 'g:')):
                values |= function_slots[token]
            elif parameters and token.startswith('p:'):
                values |= function_bindings[key][int(token[2:])]
        return values

    def function_targets(key, values):
        targets = set()
        for token in function_values(key, values):
            if token.startswith('f:') and token[2:] in functions:
                targets.add(token[2:])
            elif token.startswith('e:'):
                targets |= external[token[2:]]
        return targets

    def apply_view(key, tokens, values, *, parameters=False):
        changed = False
        for token in tokens:
            if token.startswith(('s:', 'g:')):
                changed |= grow(slots[token], values)
            elif key is not None and token.startswith('p:') and parameters:
                changed |= grow(parameter_views[key][int(token[2:])], values)
            elif key is not None and token.startswith('c:'):
                changed |= grow(call_demands[key][token[2:]], values)
                # Instantiate symbolic result aliases at this call, rather
                # than applying a caller's result type to every helper user.
                changed |= apply_view(key, resolve(key, [token]), values, parameters=parameters)
        return changed

    # Type demand on an allocator result flows into a returned nested call,
    # including calls saved in local aliases before returning.
    def returned_calls(key, tokens, seen=frozenset()):
        found = set()
        for token in tokens:
            if not token.startswith('c:') or token[2:] in seen:
                continue
            call_id = token[2:]; found.add(call_id)
            call = calls[key][call_id]; callee = target(call)
            if callee is not None:
                for value in returns[callee]:
                    if value.startswith('p:') and int(value[2:]) < len(call['arguments']):
                        found |= returned_calls(key, call['arguments'][int(value[2:])], seen | {call_id})
        return found

    from runtime.link.layout_callbacks import summaries
    callbacks = summaries(functions, target, resolve, returned_calls)
    obligations, allocations, transfers, callback_sites = {}, {}, {}, {}
    changed = True
    while changed:
        changed = False
        for row in global_views:
            changed |= apply_view(None, row['values'], {t[2:] for t in row['types']})
        for row in global_stores:
            # Constant initializers cannot contain run-time calls or parameters.
            changed |= grow(slots[row['slot']], {t[2:] for t in row['values'] if t.startswith('t:')} |
                set().union(*(slots[t] for t in row['values'] if t.startswith(('g:', 's:')))))
            changed |= grow(function_slots[row['slot']],
                {t for t in row['values'] if t.startswith(('f:', 'e:'))} |
                set().union(*(function_slots[t] for t in row['values'] if t.startswith(('g:', 's:')))))
        for key, row in functions.items():
            for view in row.get('views', []):
                changed |= apply_view(key, view['values'], {t[2:] for t in view['types']}, parameters=True)
            changed |= apply_view(key, row['returns'], result_users[key])
            for store in row.get('stores', []):
                changed |= grow(slots[store['slot']], bound(key, store['values']))
                changed |= grow(function_slots[store['slot']], function_values(key, store['values'], parameters=True))
                changed |= apply_view(key, store['values'], slots[store['slot']])
            for slot in row.get('observed_slots', []):
                for record in slots[slot]:
                    users[record].add(key)
            for values in bindings[key].values():
                for record in values:
                    users[record].add(key)
            for record in result_users[key]:
                users[record].add(key)
            returned = returned_calls(key, row['returns'])
            for call_id, call in calls[key].items():
                arguments = [bound(key, values) for values in call['arguments']]
                demand = bound(key, call['result_types'])
                demand |= call_demands[key][call_id]
                if call_id in returned:
                    demand |= result_users[key]
                involved = demand | set().union(*arguments)
                for record in involved:
                    users[record].add(key)
                callee = target(call)
                effects = call.get('effects', {})
                if demand and effects.get('fresh_result') and effects.get('size_parameters'):
                    allocations[(key, call_id)] = dict(function=key, call=call, types=sorted(demand))
                for index, effect in enumerate(effects.get('ownership', [])):
                    types = set().union(*(arguments[p] for p in effect['parameters'] if p < len(arguments)))
                    if effect['kind']=='returns':
                        types |= demand
                    if types:
                        transfers[(key, call_id, index)] = dict(function=key, call=call,
                            effect=effect, types=sorted(types))
                if callee is None:
                    if involved:
                        obligations[(key, call_id)] = dict(function=key, call=call,
                            types=sorted(involved), reason='indirect_target' if call.get('indirect') else 'external_body')
                    continue
                for index, values in enumerate(arguments):
                    previous = len(bindings[callee][index]); bindings[callee][index] |= values
                    changed |= previous != len(bindings[callee][index])
                    changed |= apply_view(key, call['arguments'][index], parameter_views[callee][index], parameters=True)
                    changed |= grow(function_bindings[callee][index],
                        function_values(key, call['arguments'][index], parameters=True))
                previous = len(result_users[callee]); result_users[callee] |= demand
                changed |= previous != len(result_users[callee])
            for effect in sorted(callbacks[key]):
                origin, pointer, arguments, result = effect
                source_arguments = arguments
                demand = bound(key, result)
                if 'r:' in result:
                    demand |= result_users[key]
                arguments = [bound(key, values) for values in arguments]
                involved = demand | set().union(*arguments)
                for callee in sorted(function_targets(key, pointer)):
                    for index, values in enumerate(source_arguments):
                        changed |= apply_view(key, values, parameter_views[callee][index], parameters=True)
                    # A resolved callback's symbolic result aliases still
                    # refer to this call's arguments, never another caller's.
                    for value in returns[callee]:
                        if value.startswith('p:'):
                            index=int(value[2:])
                            if index < len(source_arguments):
                                changed |= apply_view(key, source_arguments[index], demand, parameters=True)
                        elif value.startswith(('s:', 'g:')):
                            changed |= apply_view(key, [value], demand)
                    if involved:
                        callback_sites[(key, effect, callee)] = dict(function=key,
                            origin=dict(function=origin[0], call=origin[1]), target=callee, types=sorted(involved))
                    for record in involved:
                        users[record].add(key); users[record].add(callee)
                    for index, values in enumerate(arguments):
                        changed |= grow(bindings[callee][index], values)
                    changed |= grow(result_users[callee], demand)
    output = []
    for key, record in sorted(records.items()):
        output.append(dict(record, users=[{field: functions[f][field] for field in ('id', 'name', 'file', 'debug_file', 'line', 'column')} for f in sorted(users[key])],
            population_sites=[row for row in storage if 't:'+key in row['types']],
            pointer_slots=sorted(slot for slot, values in slots.items() if key in values),
            allocation_sites=[row for row in allocations.values() if key in row['types']],
            lifetime_sites=[row for row in transfers.values() if key in row['types']],
            callback_sites=[row for row in callback_sites.values() if key in row['types']],
            obligations=[row for row in obligations.values() if key in row['types']]))
    return dict(records=output, scope='all supplied source records, storage sites and call-flow users; live enumeration, primitive effects, alias exclusion and quiescence remain obligations')
