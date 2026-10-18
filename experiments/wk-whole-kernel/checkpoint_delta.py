"""Compare immutable named prefixes, preserving own and complete-load stops."""
from collections import Counter
from report import cause


def own(row):
    return row.get('own_body_verdict')=='admitted'


def complete(row):
    return row.get('rc')==0 and row.get('load_verification')=='admitted'


def first_stop(row,scope):
    if scope not in ['own','complete']:
        raise ValueError('unknown verdict scope: '+scope)
    if (own(row)if scope=='own'else complete(row)):
        return ''
    failed=dict(row)
    if failed['compiled']:
        if scope=='complete'and own(row):
            failed['verifier_class']=row.get('load_verifier_class')or row.get('load_verification')or'not_checked'
            failed['verifier_message']=row.get('load_verifier_message','')
        else:
            failed['verifier_class']=row.get('verifier_class')or row.get('verification')or'not_checked'
    return cause(failed)


def compare(before,after,busybox=(),scheduler=()):
    """Inputs contain the same canonical originals; auxiliary rows stay out."""
    old={r['function']:r for r in before}
    if len(old)!=len(before):raise ValueError('duplicate earlier original')
    names=[r['function']for r in after]
    if len(set(names))!=len(names):raise ValueError('duplicate current original')
    if not set(names)<=old.keys():raise ValueError('unmatched current original')
    joined=[]
    for current in after:
        name=current['function'];prior=old[name]
        row=dict(function=name,BusyBox=int(name in busybox),scheduler=int(name in scheduler))
        for prefix,source in [('before',prior),('after',current)]:
            row.update({prefix+'_compiled':int(source['compiled']),
                        prefix+'_own':int(own(source)),prefix+'_complete':int(complete(source)),
                        prefix+'_own_verdict':source.get('own_body_verdict','not_checked'),
                        prefix+'_own_cause':first_stop(source,'own'),
                        prefix+'_complete_cause':first_stop(source,'complete'),
                        prefix+'_own_PC':source.get('verifier_instruction'),
                        prefix+'_load_PC':source.get('load_verifier_instruction')})
        joined.append(row)
    summary=[];advances=[]
    for label,population in [('published prefix',joined),
                             ('BusyBox in prefix',[r for r in joined if r['BusyBox']]),
                             ('scheduler in prefix',[r for r in joined if r['scheduler']])]:
        record=dict(scope=label,common_functions=len(population))
        for field in ['compiled','own','complete']:
            for prefix in ['before','after']:
                record[prefix+'_'+field]=sum(r[prefix+'_'+field]for r in population)
        for scope in ['own','complete']:
            record['newly_'+scope+'_admitted']=sum(not r['before_'+scope]and r['after_'+scope]for r in population)
            record[scope+'_admission_lost']=sum(r['before_'+scope]and not r['after_'+scope]for r in population)
            record[scope+'_cause_changed']=sum(r['before_'+scope+'_cause']!=r['after_'+scope+'_cause']for r in population)
            classes=Counter(r['before_'+scope+'_cause']for r in population if not r['before_'+scope]and r['after_'+scope])
            advances.extend(dict(scope=label,verdict=scope,previous_cause=c,now_admitted=n,
                                 interpretation='same-name admission crosses this prior stop; recipe effects not isolated')
                            for c,n in classes.most_common())
        record['first_PC_changed']=sum((r['before_own_PC'],r['before_load_PC'])!=(r['after_own_PC'],r['after_load_PC'])for r in population)
        summary.append(record)
    return joined,summary,advances
