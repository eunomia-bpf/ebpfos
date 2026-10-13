"""Cause-first feedback for original callers of compiler-marked kfunc imports."""
def failures(rows, graph, auxiliary=()):
    from report import failure_clusters
    selected = [row for row in rows if graph[row['function']].get('native_callees')
                and not row['admitted']]
    return dict(failed_own_body_callers=len(selected),
                failure_clusters=failure_clusters(selected, [*rows, *auxiliary]))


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
