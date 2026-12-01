"""Fill corrected-analysis.md: old (clients inside the selected cgroup in component windows) and new (clients in the root cgroup) numbers side by side.

usage: corrected_tables.py corrected-analysis.md   (replaces @@SERVICES@@, @@DETAIL@@, @@CONCURRENT@@, @@WINDOWS@@)
"""
import csv,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/workspaces/store/trees/edit-loop-native/raw/pg-point-read')
RAW=BASE/'root-clients'
OLD_PG_HOST={'3155':(14.21,80145.639379),'3161':(4.76,50.248650)}
PG_OLD={r['job']+r['arm']:r for r in csv.DictReader((HERE/'cohort.csv').open())}
SV_OLD=list(csv.DictReader((HERE/'services.csv').open()))
# (service, request, version, old job, new directory, new job)
CASES=[('PostgreSQL','SELECT','direct queueing','3161','pg-direct','3254'),
       ('PostgreSQL','SELECT','placement','3155','pg-placement','3255'),
       ('Redis','SET','placement','3202','redis-placement','3259'),
       ('Redis','GET','placement','3202','redis-placement','3259'),
       ('Redis','SET','direct queueing','3184','redis-direct','3260'),
       ('Redis','GET','direct queueing','3184','redis-direct','3260'),
       ('nginx','HTTP','placement','3201','nginx-placement','3257'),
       ('nginx','HTTP','direct queueing','3185','nginx-direct','3258'),
       ('nginx','HTTP','restricted wake_affine','3235','nginx-affine','3256')]
def old(service,op,job):
    if service=='PostgreSQL':
        f=lambda r:dict(rate=float(r['tps']),p50=float(r['p50_ms']),p99=float(r['p99_ms']),err=r['failed_transactions'],cal=float(r['cal_per_transaction']),res=float(r['res_per_transaction']),req=r['transactions'])
        return f(PG_OLD[job+'native']),f(PG_OLD[job+'component']),OLD_PG_HOST[job]
    rows={r['arm']:r for r in SV_OLD if r['job']==job and r['operation']==op}
    f=lambda r:dict(rate=float(r['rate']),p50=float(r['p50_ms']),p99=float(r['p99_ms']),err=r['errors'],cal=float(r['cal_per_request']),res=float(r['res_per_request']),req=r['requests'])
    return f(rows['native']),f(rows['component']),(float(rows['native']['host_load1_max']),float(rows['native']['host_wait_ms']))
def new(service,op,directory):
    d=RAW/directory
    if service=='PostgreSQL':
        j=json.loads((d/'cohort-result.json').read_text());rows={r['arm']:r for r in j['windows']}
        f=lambda r:dict(rate=r['tps'],p50=r['p50_ms'],p99=r['p99_ms'],err=r['failed_transactions'],cal=r['cal_per_transaction'],res=r['res_per_transaction'],req=r['transactions'],clients=r['clients'],host=r['host'])
    else:
        j=json.loads((d/'service-result.json').read_text());rows={r['arm']:r for r in j['rows'] if r['operation']==op}
        f=lambda r:dict(rate=r['rate'],p50=r['p50_ms'],p99=r['p99_ms'],err=r['errors'],cal=r['cal_per_request'],res=r['res_per_request'],req=r['requests'],clients=r['clients'],host=j['host_windows'][r['arm']])
    return [f(rows[a]) for a in ('native','component','native2')]
pct=lambda a,b:f"{(b-a)/a*100:+.2f}%"
def services():
    out=['| Service / request | Version | Metric | Old: Native -> component (change) | New: Native -> component -> Native after (change vs Native / vs Native after) |','|---|---|---|---|---|']
    for s,op,ver,oj,nd,nj in CASES:
        o=old(s,op,oj);n1,c,n2=new(s,op,nd)
        for key,lab,fmt in (('rate','requests/s','{:.2f}'),('p50','p50 ms','{:.3f}'),('p99','p99 ms','{:.3f}')):
            out.append(f"| {s} {op} | {ver} | {lab} | {oj}: {fmt.format(o[0][key])} -> {fmt.format(o[1][key])} ({pct(o[0][key],o[1][key])}) | {nj}: {fmt.format(n1[key])} -> {fmt.format(c[key])} -> {fmt.format(n2[key])} ({pct(n1[key],c[key])} / {pct(n2[key],c[key])}) |")
    return '\n'.join(out)
def detail():
    out=['| Service / request | Version | Job | Window | Completed | Errors | CAL/request | RES/request | Host load1 max | vCPU wait ms | Client cgroups sampled |','|---|---|---|---|---:|---:|---:|---:|---:|---:|---|']
    for s,op,ver,oj,nd,nj in CASES:
        o=old(s,op,oj);ws=new(s,op,nd)
        for lab,r in zip(('Native','component','Native after'),ws):
            h=r['host'];cl='; '.join(k+' '+','.join(v) for k,v in r['clients']['clients'].items())
            out.append(f"| {s} {op} | {ver} | {nj} | {lab} | {int(r['req'])} | {int(float(r['err']))} | {r['cal']:.6f} | {r['res']:.6f} | {h['load1_max']} | {h['wait_ms']:.1f} | {cl} |")
        for lab,r in zip(('Native','component'),o[:2]):
            out.append(f"| {s} {op} | {ver} | {oj} (old) | {lab} | {r['req']} | {r['err']} | {r['cal']:.6f} | {r['res']:.6f} | {o[2][0]} (whole job) | {o[2][1]:.1f} (whole job) | not recorded |")
    return '\n'.join(out)
def concurrent_rows(d):
    j=json.loads((d/'concurrent-result.json').read_text())
    return {(r['window'],r['service']+' '+r['operation']):r for r in j['rows']},j
def concurrent():
    runs=[('3250 (old)',concurrent_rows(BASE/'concurrent')),('3261 (new)',concurrent_rows(RAW/'concurrent'))]
    ops=['postgres SELECT','redis SET','redis GET','nginx HTTP']
    out=['| Service / request | Metric | Run | a Native | b own version per cgroup | c direct queueing machine-wide | d placement machine-wide |','|---|---|---|---:|---:|---:|---:|']
    for op in ops:
        for m,lab,fmt in (('rate','requests/s','{:.2f}'),('p50_ms','p50 ms','{:.3f}'),('p99_ms','p99 ms','{:.3f}'),('requests','completed','{:.0f}'),('errors','errors','{:.0f}'),('cal_per_request','CAL/request','{:.6f}'),('res_per_request','RES/request','{:.6f}')):
            for name,(rows,_) in runs:
                cells=[]
                for w in 'abcd':
                    r=rows[(w,op)];c=fmt.format(float(r[m]))
                    if m in('rate','p50_ms','p99_ms') and w!='a':c+=' ('+pct(float(rows[('a',op)][m]),float(r[m]))+')'
                    cells.append(c)
                out.append(f"| {op.replace('postgres','PostgreSQL').replace('redis','Redis')} | {lab} | {name} | "+' | '.join(cells)+' |')
    return '\n'.join(out)
def windows():
    out=['| Run | Window | Joint CAL | Joint RES | Requests (all services) | (CAL+RES)/request | Host load1 max | vCPU wait ms | Redis rounds | Client cgroups sampled | Publications linked/restored (errors) |','|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|']
    for name,d in (('3250 (old)',BASE/'concurrent'),('3261 (new)',RAW/'concurrent')):
        rows,j=concurrent_rows(d)
        for w in 'abcd':
            rr=[rows[(w,o)] for o in ('postgres SELECT','redis SET','redis GET','nginx HTTP')]
            last=max(rr,key=lambda r:r['seconds']);tot=sum(r['requests'] for r in (rr[0],rr[1],rr[2],rr[3]))
            v=j['windows'][w];h=v['host']
            cl=('; '.join(k+' '+','.join(x) for k,x in v['client_snapshot']['clients'].items()) if 'client_snapshot' in v else '/'.join(sorted(set(v['clients'].values())))+' (recorded per service, in the service cgroups)')
            pub=', '.join(f"{k} {x['linked']}/{x['restored']} ({x['publication_error']},{x['restoration_error']})" for k,x in v['publications'].items()) or 'none'
            out.append(f"| {name} | {w} | {last['cal_delta']} | {last['res_delta']} | {int(tot)} | {(last['cal_delta']+last['res_delta'])/tot:.6f} | {h['load1_max']} | {h['wait_ms']:.1f} | {rr[1].get('rounds')} | {cl} | {pub} |")
    return '\n'.join(out)
def main():
    p=Path(sys.argv[1]);t=p.read_text()
    for key,fn in (('@@SERVICES@@',services),('@@DETAIL@@',detail),('@@CONCURRENT@@',concurrent),('@@WINDOWS@@',windows)):
        assert key in t,key;t=t.replace(key,fn())
    p.write_text(t)
if __name__=='__main__':main()
