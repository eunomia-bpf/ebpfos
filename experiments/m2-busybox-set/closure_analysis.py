"""Reports on the LLVM call graph; never emits or transforms kernel code."""
from collections import Counter, defaultdict


def closure(graph, root):
    seen, work = set(), [root]
    while work:
        name = work.pop()
        if name in seen:
            continue
        seen.add(name)
        work.extend(graph.get(name, {}).get('callees', []))
    return seen


def dependency_order(graph, nodes):
    """Leaf layers first; a residual cycle stays explicit, never becomes a leaf."""
    remaining = {name: set(graph.get(name, {}).get('callees', [])) & nodes for name in nodes}
    parents = defaultdict(set)
    for name, callees in remaining.items():
        for callee in callees:
            parents[callee].add(name)
    ready = {name for name, callees in remaining.items() if not callees}
    layers = []
    while ready:
        layers.append(sorted(ready))
        following = set()
        for name in ready:
            del remaining[name]
            for parent in parents[name]:
                if parent in remaining:
                    remaining[parent].discard(name)
                    if not remaining[parent]:
                        following.add(parent)
        ready = following
    return layers, sorted(remaining)


def historical_status(name, outcomes):
    result = outcomes.get(name)
    if not result:
        return 'unmeasured'
    if result['first_failure_stage'] in ('', 'workload'):
        return 'legacy emitted/loaded; not closure evidence'
    return result['first_failure_stage'] + '/' + result['first_failure']


def admitted_closures(graph, measurements):
    """Qualify source and generated bodies; source counts use image membership.

    Each input is a completed component admission result from stock KVM.
    The producer records which source bodies occur in its verified program;
    the report checks that no original direct dependency was omitted.
    """
    accepted = set()
    auxiliary = {n for n, row in graph.items()
                 if row.get('binding') or row.get('compiler_generated')}
    for result in measurements:
        if result['external_native_dependencies'] or result['unresolved_indirect_calls']:
            continue
        # Generated code has the same body obligation as source code. Only
        # exact auxiliary receipts can qualify compiler-generated graph nodes;
        # they cannot promote a probe-only original into a source admission.
        compiled = set(result['compiled_source_functions']) | (
            set(result.get('compiled_auxiliary_functions', ())) & auxiliary)
        verified = set(result['admitted_source_functions']) | (
            set(result.get('admitted_auxiliary_functions', ())) & auxiliary)
        for name in compiled & verified:
            members = closure(graph, name)
            if not members <= compiled & verified:
                continue
            if any(n not in graph or graph[n]['declaration'] or graph[n]['indirect_sites']
                   for n in members):
                continue
            accepted.add(name)
    return accepted


def configured_small_closures(graph,records,image,qualified):
    """Find deficits of one/two bodies across the image, not only traced roots.

    Stop once three unproved bodies occur: further edges cannot shrink that
    deficit. This avoids constructing every large configured closure.
    """
    result=[]
    for root in sorted(set(image)-qualified):
        seen,missing,work=set(),set(),[root]
        while work:
            name=work.pop()
            if name in seen: continue
            seen.add(name)
            node=graph.get(name)
            if not node or node['declaration'] or node['indirect_sites']: break
            if name not in qualified: missing.add(name)
            if len(missing)>2: break
            work.extend(node['callees'])
        else:
            if missing:
                result.append({'function':root,'size':len(seen),'members':sorted(seen),
                    'missing_function_proofs':sorted(missing),
                    'requirements':sorted({i for n in seen for i in records.get(n,{}).get('idioms',[])
                                           if not i.startswith('native_effect:')})})
    return sorted(result,key=lambda r:(len(r['missing_function_proofs']),r['size'],r['function']))


def configured_barriers(graph, image, qualified=()):
    """Return M2's disjoint first structural barrier for each image root."""
    parents = defaultdict(set)
    for name, record in graph.items():
        for callee in record['callees']:
            parents[callee].add(name)

    def ancestors(seeds):
        reached, work = set(seeds), list(seeds)
        while work:
            for parent in parents[work.pop()]:
                if parent not in reached:
                    reached.add(parent)
                    work.append(parent)
        return reached

    unavailable = ancestors({n for n, r in graph.items() if r['declaration']} |
                            {c for r in graph.values() for c in r['callees'] if c not in graph})
    indirect = ancestors({n for n, r in graph.items() if r['indirect_sites']})
    barriers = {}
    for name in image:
        if name not in graph or graph[name]['declaration']:
            barrier = 'no_root_ir_body'
        elif name in unavailable:
            barrier = 'closure_reaches_unavailable_body'
        elif name in indirect:
            barrier = 'closure_reaches_unresolved_indirect_call'
        else:
            barrier = 'closed_direct_graph_admitted' if name in qualified else 'closed_direct_graph_unverified'
        barriers[name] = barrier
    return barriers


def configured_coverage(graph, records, image, qualified=()):
    """Propagate open edges and idiom unions across the whole configured graph."""
    barriers = configured_barriers(graph, image, qualified)
    parents = defaultdict(set)
    for name, record in graph.items():
        for callee in record['callees']:
            parents[callee].add(name)
    requirements = {n: {i for i in records.get(n, {}).get('idioms', [])
                        if not i.startswith('native_effect:')} for n in graph}
    work = list(graph)
    queued = set(work)
    while work:
        name = work.pop()
        queued.remove(name)
        for parent in parents[name]:
            if not requirements[name] <= requirements[parent]:
                requirements[parent].update(requirements[name])
                if parent not in queued:
                    queued.add(parent)
                    work.append(parent)
    classes = Counter()
    closed = []
    for name, multiplicity in image.items():
        barrier = barriers[name]
        classes[barrier] += multiplicity
        if barrier.startswith('closed_direct_graph_'):
            closed.append({'function': name, 'requirements': sorted(requirements[name]),
                           'external_or_missing': [], 'unresolved_indirect': []})
    model = conditional_greedy(closed)
    model['excluded_open_closures'] = len(image) - len(closed)
    return dict(classes), model


def analyze(census, roots, outcomes, closure_measurements=()):
    graph = {r['function']: r for r in census['call_graph']}
    records = {r['function']: r for r in census['functions']}
    image = Counter(census['image_functions'])
    qualified = admitted_closures(graph, closure_measurements)
    rejected = {n for n in roots if outcomes.get(n, {}).get('first_failure_stage')
                not in (None, '', 'workload')}
    rows, leaf_callers = [], defaultdict(set)
    for root in roots:
        members = closure(graph, root)
        unavailable = sorted(n for n in members if n not in graph or graph[n]['declaration'])
        indirect = sorted(n for n in members if graph.get(n, {}).get('indirect_sites'))
        requirements = sorted({i for n in members for i in records.get(n, {}).get('idioms', [])
                               if not i.startswith('native_effect:')})
        layers, residual = dependency_order(graph, members)
        # Unknown indirect targets or missing IR cannot be certified by treating
        # an empty observed idiom set as complete.
        row = {'function': root, 'members': sorted(members), 'size': len(members),
               'external_or_missing': unavailable, 'unresolved_indirect': indirect,
               'requirements': requirements, 'leaf_first': layers,
               'cycle_or_cycle_dependent': residual,
               'observed_idioms_covered': not requirements and not unavailable and not indirect,
               'closure_compiled_admitted': True if root in qualified else None,
               'missing_function_proofs': sorted(members - qualified),
               'historical_callees': {n: historical_status(n, outcomes)
                                     for n in sorted(graph.get(root, {}).get('callees', []))}}
        rows.append(row)
        if root in rejected:
            for n in members - {root}:
                if n in graph and not graph[n]['declaration'] and not graph[n].get('binding') and not graph[n]['callees'] and not graph[n]['indirect_sites']:
                    leaf_callers[n].add(root)
    leaves = []
    for name, callers in leaf_callers.items():
        leaves.append({'function': name, 'rejected_callers_reached': len(callers),
                       'direct_rejected_callers': sum(name in graph[r]['callees'] for r in callers),
                       'callers': sorted(callers), 'legacy_status': historical_status(name, outcomes),
                       'own_idioms': sorted(i for i in records[name]['idioms'] if not i.startswith('native_effect:')),
                       # A tested leaf does not establish an untested caller
                       # context or its compiled link. Count only qualified roots.
                       'confirmed_callers_unblocked': len(callers & qualified),
                       'closure_compiled_admitted': name in qualified})
    leaves.sort(key=lambda r: (-r['rejected_callers_reached'], r['function']))
    configured_classes, configured_model = configured_coverage(graph, records, image, qualified)
    return {'denominator': sum(image.values()), 'unique_image_names': len(image),
            'duplicate_image_names': {n: c for n, c in image.items() if c > 1},
            'image_names_without_ir_definition': sorted(n for n in image if n not in graph or graph[n]['declaration']),
            'linked_ir_definitions': sum(not r['declaration'] and not r.get('binding') and
                                         not r.get('compiler_generated') for r in graph.values()),
            'compilation_graph': census.get('compilation_graph', {}),
            'confirmed_closure_complete': sum(c for n, c in image.items() if n in qualified),
            'qualified_functions': sorted(qualified),
            'closure_tests_completed': len(closure_measurements),
            'configured_first_structural_barrier': configured_classes,
            'configured_conditional_coverage': configured_model,
            'configured_small_closures': configured_small_closures(graph,records,image,qualified),
            'image_root_definition': 'Defined ELF STT_FUNC symbols, including distinct local symbols with identical names; labels and data excluded. IR-only callees remain dependencies.',
            'cohort_closures': rows, 'leaf_candidates': leaves}


def conditional_greedy(rows):
    """All direct callees' own idioms must be handled; open graphs stay excluded."""
    from fractions import Fraction
    eligible = [r for r in rows if not r['external_or_missing'] and not r['unresolved_indirect']]
    requirements = {r['function']: frozenset(r['requirements']) for r in eligible}
    covered = {n for n, ids in requirements.items() if not ids}
    initial = sorted(covered)
    handled, steps = set(), []
    while len(covered) < len(requirements):
        choices = []
        for bundle in {ids - handled for n, ids in requirements.items() if n not in covered}:
            newly = {n for n, ids in requirements.items() if n not in covered and ids <= handled | bundle}
            choices.append((Fraction(len(newly), len(bundle)), len(newly), -len(bundle), tuple(sorted(bundle)), newly))
        _, _, _, added, newly = max(choices, key=lambda c: c[:4])
        covered.update(newly)
        handled.update(added)
        steps.append({'added': list(added), 'handled': sorted(handled),
                      'more_functions': len(newly), 'covered': len(covered), 'functions': sorted(newly)})
    return {'eligible': len(eligible), 'excluded_open_closures': len(rows) - len(eligible),
            'initial_idiom_free_closures': initial, 'steps': steps}
