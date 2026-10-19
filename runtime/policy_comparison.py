"""Equal-volume workload comparisons shared by named runtime experiments."""

def uniform_comparisons(processes,overlap,run,policies,*,mixed_policies=('mixed','opposite')):
    """Compare complete equal-volume windows, retaining every uniform control.

    These are chronological workload observations, not a causal policy proof.
    A short control cannot price a longer mixed batch.
    """
    assert policies and len(set(policies))==len(policies)
    windows={}
    for window in overlap:
        if window['run']!=run:continue
        phase=window['phase'];arm=window['arm']
        local=[x for x in processes if x['run']==run and x['arm']==arm and x['phase']==phase]
        assert len(local)==2 and {int(x['group'])for x in local}=={0,1}
        assert (arm,phase)not in windows
        windows[arm,phase]=dict(window,volume=tuple(int(next(x for x in local if int(x['group'])==g)['jobs'])for g in range(2)))
    output=[]
    for policy in mixed_policies:
        for phase in sorted(p for arm,p in windows if arm=='compiled'and p.endswith('-'+policy)):
            mixed=windows['compiled',phase];native=windows['native',phase]
            assert mixed['volume']==native['volume']
            assert mixed['overlap_ns']>0 and native['overlap_ns']>0
            for uniform in policies:
                controls=sorted(p for arm,p in windows if arm=='compiled'and p.endswith('-'+uniform))
                assert controls,('missing uniform policy',uniform)
                for control in controls:
                    c=windows['compiled',control];n=windows['native',control]
                    assert mixed['volume']==c['volume']==n['volume'],('unequal request volume',phase,control)
                    assert c['overlap_ns']>0 and n['overlap_ns']>0
                    raw=mixed['makespan_ns']/c['makespan_ns']
                    normalized=(mixed['makespan_ns']/native['makespan_ns'])/(c['makespan_ns']/n['makespan_ns'])
                    output.append(dict(run=run,mixed_phase=phase,uniform_policy=uniform,uniform_phase=control,
                        client0_requests=mixed['volume'][0],client1_requests=mixed['volume'][1],
                        mixed_ns=mixed['makespan_ns'],uniform_ns=c['makespan_ns'],
                        mixed_native_ns=native['makespan_ns'],uniform_native_ns=n['makespan_ns'],
                        mixed_over_uniform=raw,matched_native_ratio=normalized,
                        scope='whole concurrent equal-volume batches; every chronological control retained; no causal proof'))
    assert output,'no mixed/opposite windows to compare'
    return output
