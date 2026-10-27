"""Keep independent global successes, without promoting load membership."""

import run

def apply(measured,raw='',row=None):
    row=row or dict(function='owner',id=1,compiled=True)
    run.apply_verdict(row,measured,raw,'prog BPF program load failed'if measured['rc']else'')
    return row

safe="Func#1 ('owner') is safe for any args that match its prototype"


def test_retained_body_verdicts():
    global x
    x=apply(dict(rc=0,retained_global_successes=[safe]))
    assert x['admitted']and x['global_root_verified']and x['own_body_verdict']=='admitted'
    assert x['load_verification']=='admitted'and not x['load_verifier_message']
    x=apply(dict(rc=-13),"R1 invalid mem access 'scalar'",x)
    assert not x['admitted']and 'retained_global_successes'not in x
    x=apply(dict(rc=-13,retained_global_successes=[safe]),"R1 invalid mem access 'scalar'")
    assert x['admitted']and x['load_verification']=='verifier_failure'and x['rc']==-13
    x=apply(dict(rc=0,retained_global_successes=["Func#1 ('owner') is global and assumed valid."]))
    assert not x['admitted']and x['own_body_verdict']=='not_checked'
    print('RETAINED_BODY_VERDICTS_PASS positives=2 negative=1 stale_cleared=1 load_failure_preserved=1')
