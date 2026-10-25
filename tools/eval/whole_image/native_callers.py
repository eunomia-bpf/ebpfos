"""Cause-first feedback for original callers of compiler-marked kfunc imports."""
def failures(rows, graph, auxiliary=(), busybox=None):
    from collections import defaultdict
    from report import failure_clusters, cause, owner
    selected = [row for row in rows if graph[row['function']].get('native_callees')
                and not row['admitted']]
    waiting = [row for row in selected
               if row.get('dependency_status') == 'dependency not compiled']
    callers = defaultdict(set)
    for row in waiting:
        for dependency in row['blocking_dependencies']:
            callers[dependency].add(row['function'])
    by_name = {row['function']: row for row in [*rows, *auxiliary]}
    paths = None if busybox is None else {
        row['callee']: row['functions'] for row in busybox['blocking_callees']}
    blockers = []
    for dependency, names in callers.items():
        row = by_name.get(dependency)
        diagnostic = cause(row) if row is not None else 'unavailable body or binding'
        blockers.append(dict(callee=dependency, functions=len(names),
            busybox_paths=None if paths is None else paths.get(dependency, 0),
            cause=diagnostic, owner=owner(diagnostic, [])))
    blockers.sort(key=lambda row: (-row['functions'],
        -(row['busybox_paths'] or 0), row['callee']))
    return dict(failed_own_body_callers=len(selected),
                failure_clusters=failure_clusters(selected, [*rows, *auxiliary]),
                dependency_waiting_callers=len(waiting),
                dependency_blockers=blockers)


def line(data, maximum=4):
    clusters = data.get('failure_clusters', [])
    if not clusters:
        return ''
    selected = clusters[:maximum]
    reasons = [f'`{row["cause"]}` {row["functions"]} ({row["owner"]})'
               for row in selected]
    other = sum(row['functions'] for row in clusters[maximum:])
    if other:
        reasons.append(f'other causes {other}')
    return (f'Native-set callers without own-body admission '
            f'({data["failed_own_body_callers"]}): '+ '; '.join(reasons)+'.')
