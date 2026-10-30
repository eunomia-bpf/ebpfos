"""Symbolic indirect-call effects, substituted separately at each source call.

Do not independently join callback and payload parameters in a shared helper:
that loses which callback was actually passed with each payload type. These
summaries are source-analysis data; they never copy executable callee bodies.
"""


def summaries(functions, target, resolve, returned_calls):
    def tokens(values):
        return tuple(sorted(set(values)))

    def effect(origin, callee, arguments, result):
        return (origin, tokens(callee), tuple(tokens(arg) for arg in arguments), tokens(result))

    result = {key: set() for key in functions}
    for key, row in functions.items():
        returned = returned_calls(key, row['returns'])
        for call in row['calls']:
            if call.get('indirect'):
                demand = set(call['result_types'])
                if call['id'] in returned:
                    demand.add('r:')
                result[key].add(effect((key, call['id']), resolve(key, call.get('callee_values', [])),
                    [resolve(key, arg) for arg in call['arguments']], demand))

    changed = True
    while changed:
        changed = False
        for key, row in functions.items():
            returned = returned_calls(key, row['returns'])
            for call in row['calls']:
                callee = target(call)
                if callee is None:
                    continue

                def substitute(values):
                    answer = set()
                    for value in values:
                        if value.startswith('p:'):
                            index = int(value[2:])
                            if index < len(call['arguments']):
                                answer.update(resolve(key, call['arguments'][index]))
                        elif value=='r:':
                            answer.update(call['result_types'])
                            if call['id'] in returned:
                                answer.add('r:')
                        else:
                            answer.add(value)
                    return answer

                # Recursion can add another symbolic instantiation, but not
                # an unbounded call-path string. Canonical effects deduplicate.
                for origin, pointer, arguments, demand in list(result[callee]):
                    expanded = effect(origin, substitute(pointer),
                        [substitute(arg) for arg in arguments], substitute(demand))
                    if expanded not in result[key]:
                        result[key].add(expanded); changed = True
    return result
