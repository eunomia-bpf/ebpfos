"""Prepare the coordinator's fresh-socket BBR component using the shared producer."""
import json
from pathlib import Path
from runtime.link.source_proposal import prepare
from runtime.link.components import Components

TREE = Path('/workspaces/store/trees/edit-loop-native')
ROOT = Path('/workspaces/repository')
OUT = TREE/'raw/tcp-bbr-socket-init-20261130'
FUNCTIONS = [
    'bbr_check_probe_rtt_done', 'bbr_cwnd_event_tx_start', 'bbr_get_info',
    'bbr_init', 'bbr_init_pacing_rate_from_rtt', 'bbr_lt_bw_interval_done',
    'bbr_lt_bw_sampling', 'bbr_main', 'bbr_min_tso_segs',
    'bbr_packets_in_net_at_edt', 'bbr_quantization_budget',
    'bbr_reset_probe_bw_mode', 'bbr_set_pacing_rate', 'bbr_set_state',
    'bbr_sndbuf_expand', 'bbr_ssthresh', 'bbr_undo_cwnd',
    'tcp_init_congestion_control',
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = ROOT/'kernel/net/ipv4/tcp_bbr.c'
    candidate = OUT/'tcp_bbr.c'
    init = (ROOT/'kernel/net/ipv4/tcp_cong.c').read_text()
    begin = init.index('void tcp_init_congestion_control(struct sock *sk)')
    end = init.index('\n}', begin) + 2
    body = init[begin:end]
    marker = '\ttcp_sk(sk)->prior_ssthresh = 0;'
    body = body.replace(marker, """\tchar scope[32];
\tstruct cgroup *cg = sock_cgroup_ptr(&sk->sk_cgrp_data);

\t/* The socket owns its cgroup reference, including in RX softirq context. */
\tif (cg && cgroup_name(cg, scope, sizeof(scope)) == 14 &&
\t    !strcmp(scope, "nginx-selected"))
\t\ticsk->icsk_ca_ops = &tcp_bbr_cong_ops;

""" + marker)
    candidate.write_text('#include <linux/cgroup.h>\n' + source.read_text() + '\n' + body + '\n')
    overlay = OUT/'overlay.json'
    overlay.write_text(json.dumps(dict(version=0, roots=[dict(type='file', name=str(source),
        **{'external-contents': str(candidate)})])) + '\n')
    prepare(TREE, 'net/ipv4/.tcp_cubic.o.cmd', FUNCTIONS, OUT/'units',
        source=source, overlay=overlay, native_entry_abi=True, lower_only=True,
        codegen_options=())
    catalog = Components.discover(OUT/'units/source.bc', TREE/'inputs/native.vmlinux',
        work=OUT/'discovery', reader=TREE/'compiler/link-units', after_initmem=True)
    selected = [c for c in catalog.list() if 'tcp_init_congestion_control' in c['members']]
    (OUT/'selected.json').write_text(json.dumps(dict(components=selected), indent=2)+'\n')
    print(json.dumps([dict(id=c['id'],members=c['members'],entries=c['entry_points'],
        bindings=c.get('bindings', []),entry_bindings=c.get('entry_bindings', [])) for c in selected]))


if __name__ == '__main__':
    main()
