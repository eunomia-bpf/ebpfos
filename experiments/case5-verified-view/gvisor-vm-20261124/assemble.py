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
open(G+'/analysis.md','w').write(text)
print('\n'.join(out))
