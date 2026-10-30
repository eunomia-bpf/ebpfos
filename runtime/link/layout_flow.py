"""Compose nominal source populations and opaque call users, without tier policy.

Parameter summaries are substituted at each call. A shared void-pointer helper
can belong to several layout publications; its callers never acquire one
another's types. These are source sites, not a snapshot of live allocations.
"""
from collections import defaultdict


def derive(documents):
    functions, records, storage = {}, {}, []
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
        for record in document['records']:
            if 'id' in record:
                # The plugin emits the same nominal identity for source users.
                for user in record['users']:
                    direct[record['id']].add((user['debug_file'], user['line'], user['name']))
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
    result_users = defaultdict(set)
    users = defaultdict(set)
    by_source = defaultdict(set)
    for key, row in functions.items():
        by_source[(row['debug_file'], row['line'], row['name'])].add(key)
    for record, identities in direct.items():
        for identity in identities:
            users[record] |= by_source[identity]

    def bound(key, tokens):
        result = set()
        for token in resolve(key, tokens):
            if token.startswith('t:'):
                result.add(token[2:])
            elif token.startswith('p:'):
                result |= bindings[key][int(token[2:])]
        return result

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

    obligations = {}
    changed = True
    while changed:
        changed = False
        for key, row in functions.items():
            for values in bindings[key].values():
                for record in values:
                    users[record].add(key)
            for record in result_users[key]:
                users[record].add(key)
            returned = returned_calls(key, row['returns'])
            for call_id, call in calls[key].items():
                arguments = [bound(key, values) for values in call['arguments']]
                demand = bound(key, call['result_types'])
                if call_id in returned:
                    demand |= result_users[key]
                involved = demand | set().union(*arguments)
                callee = target(call)
                if callee is None:
                    if involved:
                        obligations[(key, call_id)] = dict(function=key, call=call,
                            types=sorted(involved), reason='indirect_target' if call.get('indirect') else 'external_body')
                    continue
                for index, values in enumerate(arguments):
                    previous = len(bindings[callee][index]); bindings[callee][index] |= values
                    changed |= previous != len(bindings[callee][index])
                previous = len(result_users[callee]); result_users[callee] |= demand
                changed |= previous != len(result_users[callee])
    output = []
    for key, record in sorted(records.items()):
        output.append(dict(record, users=[{field: functions[f][field] for field in ('id', 'name', 'file', 'debug_file', 'line', 'column')} for f in sorted(users[key])],
            population_sites=[row for row in storage if 't:'+key in row['types']],
            obligations=[row for row in obligations.values() if key in row['types']]))
    return dict(records=output, scope='all supplied source records, storage sites and call-flow users; live enumeration, primitive effects, alias exclusion and quiescence remain obligations')
