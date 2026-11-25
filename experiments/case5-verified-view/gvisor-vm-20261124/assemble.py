"""Format results.csv into analysis.md (formatting only)."""
import csv,statistics,sys
G='/workspaces/.agent-state/claude-sub/GVISOR'
rows=list(csv.DictReader(open(G+'/results.csv')))
ok=[r for r in rows if r['status']=='ok']
f=lambda v,d=2:f'{float(v):,.{d}f}'
out=['','## Results','','| Arm | Job | Container nginx req/s | p99 ms | Timeouts | Trusted peer nginx req/s | p99 ms | PostgreSQL tps | p99 ms | Container / peer |',
     '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for r in rows:
    if r['status']!='ok':out.append(f"| {r['arm']} | {r['job']} | {r['status']} | | | | | | | |");continue
    out.append(f"| {r['arm']} | {r['job']} | {f(r['nginx_rps'])} | {f(r['nginx_p99_ms'])} | {r['nginx_timeouts']} | {f(r['peer_rps'])} | "
               f"{f(r['peer_p99_ms'])} | {f(r['pg_tps'])} | {f(r['pg_p99_ms'],1)} | {float(r['nginx_rps'])/float(r['peer_rps']):.3f} |")
native=[r for r in ok if r['arm']=='native-control']
ratio='pending'
if native:
    mean=lambda k:statistics.mean(float(r[k]) for r in native)
    ratio=f"{statistics.mean(float(r['nginx_rps'])/float(r['peer_rps']) for r in native):.3f}"
    out+=['','Relative to the mean of this runner\'s Native control runs '+', '.join(r['job'] for r in native)+
          ' (same runner, same hours; each arm a single contended window):','',
          '| Arm | Job | Container req/s | Container p99 | Trusted peer req/s | Trusted peer p99 | PostgreSQL tps | PostgreSQL p99 |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in ok:
        if r['arm'].startswith('native-out'):continue
        q=lambda k:f"{float(r[k])/mean(k):.3f}"
        out.append(f"| {r['arm']} | {r['job']} | {q('nginx_rps')} | {q('nginx_p99_ms')} | {q('peer_rps')} | {q('peer_p99_ms')} | {q('pg_tps')} | {q('pg_p99_ms')} |")
remaining=sys.argv[1] if len(sys.argv)>1 else ''
text=open(G+'/analysis-head.md').read()+'\n'.join(out)+'\n'+open(G+'/analysis-body.md').read()
text=text.replace('@NATIVE_RATIO@',ratio).replace('@REMAINING@',remaining)
ratios={}
for r in ok:ratios.setdefault(r['arm'],[]).append((r['job'],float(r['nginx_rps'])/float(r['peer_rps'])))
for arm in ('gvisor','vm-stock','native-control'):
    values=ratios.get(arm,[])
    text=text.replace('@RATIOS_'+arm+'@',', '.join(f'{v:.3f} ({j})' for j,v in values) or 'pending')
    if arm!='native-control':
        base=[v for _,v in ratios.get('native-control',[])]
        share=f"{100*statistics.mean(v for _,v in values)/statistics.mean(base):.0f} %" if values and base else 'pending'
        text=text.replace('@SHARE_'+arm+'@',share)
keys=('nginx_rps','nginx_p99_ms','peer_rps','peer_p99_ms','pg_tps','pg_p99_ms','nginx_timeouts','guest_steal_fraction')
for arm in ('gvisor','vm-stock','native-control'):
    runs=[r for r in ok if r['arm']==arm]
    for k in keys:
        vals=[float(r[k]) for r in runs if r.get(k) not in (None,'')]
        text=text.replace('@ABS_'+arm+'_'+k+'@',f'{min(vals):,.4g}-{max(vals):,.4g}' if vals else 'pending')
        if native and k in keys[:6]:
            rel=[v/mean(k) for v in vals]
            text=text.replace('@REL_'+arm+'_'+k+'@',f'{min(rel):.2f}-{max(rel):.2f}x' if rel else 'pending')
open(G+'/analysis.md','w').write(text)
print('\n'.join(out))
