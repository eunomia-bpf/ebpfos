"""Check field requests and run the bounded TCP writer with both grants."""
import csv
import errno
import gzip
from pathlib import Path
import struct
import sys

import pytest

from tools.aot.elf import ELF, btf_extensions
from runtime.tests.fixtures.safety_policy import build_contract_objects
from tests.toolchain import libbpf
from tools import toolchain
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def writers(tmp_path_factory, pytestconfig):
    cases = {f'case-{i}': ([f'CASE={i}'],) for i in range(9)}
    return build_contract_objects(tmp_path_factory, pytestconfig, 'type-authority',
                                  ROOT / 'runtime/measure/type_authority.bpf.c', cases)


def test_tcp_field_relocations(writers):
    for case, fields in ((6, [0]), (7, [1]), (8, [0, 1])):
        obj = ELF(writers[f'case-{case}.o'], machine=247)
        data = {s.name: s.data for s in obj.sections}
        code = data['struct_ops']
        assert '.struct_ops' in data and '.bpf.native' not in data
        insns = list(struct.iter_unpack('<BBhi', code))
        assert all(op != 0x85 for op, *_ in insns)
        stores = [i * 8 for i, (op, *_) in enumerate(insns) if op == 0x63]
        assert len(stores) == len(fields)
        ext = btf_extensions(data['.BTF.ext'], data['.BTF'])
        members = [(pos, bytes.fromhex(access).decode()) for label, section, records in ext
                   if label == 'core' and section == b'struct_ops'.hex()
                   for pos, _, access, kind in records if kind == 0 and pos in stores]
        assert members == list(zip(stores, [f'0:{field}' for field in fields], strict=True))


@pytest.mark.guest
def test_type_authority_default(request, tmp_path, writers):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'type-authority'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    commands = []

    def build(arguments):
        run_logged(arguments, commands=commands, record=output/'build.json',
                   record_output=True, text=True)

    binder = tmp_path / 'field-authority.o'
    build([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'field-authority-host-plain.o', '--output', binder])
    loader = tmp_path / 'loader'
    build(['clang++-18', '-std=c++17', '-O2', '-static',
           toolchain.path('guest-runtime-measure-type_authority_load.o'), binder, library,
           '-lelf', '-lz', '-lzstd', '-o', loader])
    files = {'loader': loader, **writers}
    fields = {'default': '', 'flags': 'task_struct.flags', 'pid': 'task_struct.pid',
              'window': 'tcp_sock.snd_cwnd', 'counter': 'tcp_sock.snd_cwnd_cnt',
              'both': 'tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt'}
    for label, selection in fields.items():
        grant = f'ebpfos_safe_writes={selection}' if selection else ''
        launch = 'set -e\n'
        if label == 'both':
            launch += '/bin/busybox ip link set lo up\n'
        for policy in ('safe', 'livepatch'):
            action = ' run' if label == 'both' and policy == 'safe' else ''
            launch += f'/loader {policy}{action} > /output/{policy}.csv 2> /output/{policy}.log\n'
        guest(tmp_path / 'guest', output, image.resolve(), files, launch, label,
              kernel_args=grant, memory_mib=2048, timeout_seconds=240, retire_staging=True)
        directory = output / label
        with gzip.open(directory / 'cmdline.gz', 'rt') as stream:
            grants = [arg for arg in stream.read().split() if arg.startswith('ebpfos_safe_writes=')]
            assert grants == ([grant] if grant else [])
        with gzip.open(directory / 'launch.rc.gz', 'rt') as stream:
            assert stream.read().strip() == '0'
        for policy in ('safe', 'livepatch'):
            check_requests(directory, policy)
        traffic = directory / 'connections.csv.gz'
        if label != 'both':
            assert not traffic.exists()
            continue
        with gzip.open(traffic, 'rt') as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 6 and len({row['id'] for row in rows}) == 1, rows
        for trial in range(3):
            first, second = rows[2 * trial:2 * trial + 2]
            for batch, row in enumerate((first, second)):
                assert (int(row['trial']), int(row['batch'])) == (trial, batch), row
                assert int(row['id']) > 0 and int(row['runs']) > 0, row
                assert row['retrans'] == '0', row
            assert int(first['runs']) >= 2 and int(first['after']) == int(first['before']) + 2, first
            assert second['after'] == second['before'] == first['after'], (first, second)


def check_requests(directory, policy):
    permitted = {
        'default': set(),
        'flags': {'original_field'},
        'pid': {'existing_second_field', 'callee_authority'},
        'window': {'window'},
        'counter': {'counter'},
        'both': {'window', 'counter', 'both'},
    }
    tcp_names = ('window', 'counter', 'both', 'window_unrequested', 'counter_unrequested', 'both_partial')
    names = ('original_field', 'existing_second_field', 'new_scalar_field', 'typed_pointer',
             'forged_pointer', 'partial_pointer', 'missing_authority', 'wrong_function',
             'callee_other_field', 'callee_authority') + tcp_names
    with gzip.open(directory / f'{policy}.csv.gz', 'rt') as stream:
        for name, row in zip(names, csv.DictReader(stream), strict=True):
            assert row['case'] == name, row
            with gzip.open(directory / f'{policy}-{name}.verifier.gz', 'rt') as log:
                text = log.read()
            detail = (directory.name, policy, row, text[-1000:])
            allowed = policy == 'livepatch' or name in permitted[directory.name]
            if name in tcp_names:
                assert "func 'cong_avoid' arg0 has btf_id " in text, detail
                assert '=trusted_ptr_tcp_sock(' in text, detail
            if allowed:
                assert row['loaded'] == '1' and row['error'] == '0', detail
            else:
                assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, detail
                assert 'safe policy: write to non-allowlisted shared field' in text, detail
            # The retired type-wide grant must never account for a load.
            assert 'relies on verifier option F' not in text, detail


@pytest.mark.guest
@pytest.mark.parametrize('algorithm', ['cubic', 'reno'])
def test_cubic_array_writes(request, tmp_path, algorithm):
    """Use the prepared TCP bodies in their actual subsystem slots."""
    import json
    import subprocess
    from runtime.tests.fixtures.safety_policy import _fixture_includes

    tree = request.config.getoption('--runtime-tree')
    if not tree:
        pytest.skip('provide --runtime-tree with prepared TCP callbacks')
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    reno = algorithm == 'reno'
    names = (('tcp_reno_cong_avoid', 'tcp_reno_ssthresh') if reno else
             ('cubictcp_cwnd_event_tx_start', 'cubictcp_recalc_ssthresh',
              'cubictcp_init', 'cubictcp_state', 'cubictcp_cong_avoid', 'cubictcp_acked'))
    names += ('tcp_reno_undo_cwnd', 'tcp_slow_start', 'tcp_cong_avoid_ai')
    library = libbpf()
    includes = _fixture_includes(library)
    out = request.config.getoption('--guest-results') / f'{algorithm}-fields'
    out.mkdir(parents=True, exist_ok=True)

    def build(*args, source=None):
        subprocess.run(args, cwd=tmp_path, check=True, input=source, text=True)

    build('clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-D'+algorithm.upper(), '-fshort-wchar',
          '-emit-llvm', '-c', ROOT/'runtime/tests/entry_bounds.bpf.c', '-o', 'slots.bc')
    inputs = {name: prepared/providers[name][0]/'load.bc' for name in names}
    if not reno:
        # Rebuild the reverse scan and lookup from the original IR. Prepared
        # bodies have already expanded both into integer operations.
        from tools.aot.lower_stage import runner, stages
        from tools.aot.lower_unit import lower
        native = tree/'inputs/native.vmlinux'
        compiler = tree/'compiler'
        current = tmp_path/'current'
        current.mkdir()
        build(compiler/'units', '--input', tree/'inputs/linked-ir.bc', '--out', current,
              '--native-pointer-results', '--select-function=cubictcp_cong_avoid')
        source, = current.glob('*.bc')
        plan = stages(runner(tmp_path, native), compiler)
        current_passes = {name: str(toolchain.path(name + '.so').with_suffix(''))
                          for name in ('tables', 'assembly')}
        plan = [(stage, [current_passes.get(p, p) for p in plugins], passes)
                for stage, plugins, passes in plan]
        unit = source.with_suffix('')
        lower(compiler, native, source, unit, planned=plan)
        inputs['cubictcp_cong_avoid'] = unit/'lowered.bc'
    build('llvm-link-18', '--only-needed', '--internalize', 'slots.bc', *inputs.values(), '-o', 'linked.bc')
    sites = tmp_path/'sites.tsv'
    with sites.open('w') as stream:
        subprocess.run([sys.executable, '-m', 'tools.componentizer.component_link.warning_sites',
                        tree/'inputs/native.vmlinux', *names[-2:]], stdout=stream, check=True)
    warnings = [f'tcp_congestion_ops.cong_avoid:{row.split()[0]}'
                for row in sites.read_text().splitlines()]
    assert len(warnings) == 4
    build(toolchain.path('native-component'), '--warning-sites', 'linked.bc', sites, 'lowered.bc')
    helpers = () if reno else ('__ebpfos_scalar_computation.cubictcp_cong_avoid',
               '__ebpfos_scalar_computation.cubictcp_cong_avoid.1')
    build('opt-18', '-load-pass-plugin=' + str(toolchain.path('loop-counts.so')),
          '-passes=forceattrs,always-inline,function(ebpfos-subtraction-loops,early-cse<memssa>,gvn),globaldce,verify',
          '-force-remove-attribute=noinline', *(f'-force-attribute={n}:alwaysinline' for n in names + helpers),
          'lowered.bc', '-o', 'inline.bc')
    options = []
    if not reno:
        build(toolchain.path('census-unit'), '--bindings', 'inline.bc', 'acknowledge', 'bindings.tsv')
        with (tmp_path/'bindings.tsv').open() as src, (tmp_path/'ids.csv').open('w') as dst:
            subprocess.run([tree/'compiler/koperation-ids', tree/'inputs/native.vmlinux'],
                           stdin=src, stdout=dst, check=True)
        options.append('--koperation-bindings=ids.csv')
    build(toolchain.path('bpf-codegen'), '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
          '-stack-size-section', *options, 'inline.bc', '-o', 'callbacks.o')
    obj = tmp_path/'callbacks.o'
    elf = ELF(obj, machine=247)
    sections = {s.name: s.data for s in elf.sections}
    assert not sections.get('.bpf.native')
    insns = list(struct.iter_unpack('<BBhi', sections['struct_ops']))
    calls = {8*i for i, (op, regs, *_) in enumerate(insns) if op == 0x85 and regs != 0x40}
    assert sum((op, regs) == (0x85, 0x40) for op, regs, *_ in insns) == (0 if reno else 4)
    rel, = (i for i, section in enumerate(elf.sections) if section.name == '.relstruct_ops')
    if not reno:
        # No stack stores through the BPF frame pointer after the reverse scan.
        assert not any((op & 7) in (2, 3) and (regs & 15) == 10 for op, regs, *_ in insns)
        pool, = (i for i, s in enumerate(elf.sections) if s.name == '.rodata')
        assert len(elf.sections[pool].data) == 64
        assert sum(elf.symbol_sections[info >> 32] == pool for _, info in elf.relocation_entries(rel)) == 2
    assert len(calls) == 4
    assert calls == {off for off, info in elf.relocation_entries(rel)
                     if elf.symbol_name(elf.symbols[info >> 32]) == 'bpf_ebpfos_warn_once'}
    assert sum(op == 0x95 for op, *_ in insns) == (3 if reno else 7)

    # Reuse the single-field self-store on a TCP field outside the writable set.
    if not reno:
        build('clang-18', '-target', 'bpf', '-O2', '-g', *includes, '-DCASE=6',
              '-I'+str(ROOT), '-x', 'c', '-c', '-', '-o', 'case-6.o', source=r"""
#include <linux/bpf.h>
#define snd_cwnd snd_nxt
#include "runtime/measure/type_authority.bpf.c"
""")
    build('cc', '-O2', *includes, '-c', ROOT/'tools/componentizer/idioms/field_authority.c',
          '-o', 'fields.o')
    build('clang++-18', '-std=c++17', '-O2', '-static', *includes, '-I'+str(ROOT),
          '-x', 'c++', '-', '-x', 'none', 'fields.o', library, '-lelf', '-lz', '-lzstd',
          '-o', 'loader', source=r"""
#define main field_controls
#include "runtime/measure/type_authority_load.cpp"
#undef main
#include <cassert>
#include <chrono>
#include <iterator>
#include <utility>
#include <linux/filter.h>

int main(int argc, char **argv)
{
    safe = true;
    btf *types = btf__load_vmlinux_btf();
    if (argc == 2 && !strcmp(argv[1], "control")) {
        select_fields(types, "tcp_sock", "snd_nxt", "snd_cwnd");
        load("control", 6, "entry", FIRST);
        btf__free(types);
        return 0;
    }
    bool reno = argc > 1 && !strcmp(argv[1], "reno");
    bool partial = !strcmp(argv[argc - 1], "partial");
    int root = btf__find_by_name_kind(types, "tcp_sock", BTF_KIND_STRUCT);
    assert(root > 0);
    object = bpf_object__open_file("/callbacks.o", nullptr);
    assert(!libbpf_get_error(object));
    bpf_program *p;
    bpf_object__for_each_program(p, object) {
        checked(bpf_program__set_flags(p, BPF_F_EBPFOS_COMPONENT));
        checked(bpf_program__set_safety_policy(p, BPF_POLICY_SAFE));
    }
    checked(bpf_object__prepare(object));
    bpf_ebpfos_field_access rows[7 * 12];
    unsigned used = 0;
    bpf_object__for_each_program(p, object) {
        const char *name = bpf_program__name(p);
        ebpfos_named_field_access writes[12];
        unsigned n = 0;
        assert(bpf_program__func_info_cnt(p) == 1);
        checked(ebpfos_callback_writes(types, root, reno ? nullptr : "inet_conn.icsk_ca_priv",
                name, bpf_program__insns(p), bpf_program__insn_cnt(p), writes, 12, &n));
        if (!reno) {
            int mib = btf__find_by_name_kind(types, "linux_mib", BTF_KIND_STRUCT);
            __u32 counters;
            assert(mib > 0);
            checked(ebpfos_percpu_array_writes(types, mib, "mibs", name, bpf_program__insns(p),
                    bpf_program__insn_cnt(p), writes + n, std::size(writes) - n, &counters));
            assert(counters == (!strcmp(name, "acknowledge") ? 4 : 0));
            n += counters;
            if (counters && !strcmp(argv[argc - 1], "missing")) --n;
        }
        if (partial && !strcmp(name, reno ? "grow_window" : "threshold")) {
            assert(n == 2);
            --n;
        }
        if (!n) continue;
        __u32 count;
        assert(used + n <= std::size(rows));
        checked(ebpfos_bind_field_authority(bpf_object__btf(object), bpf_program__func_info(p),
                bpf_program__func_info_cnt(p), sizeof(bpf_func_info), writes, n,
                rows + used, std::size(rows) - used, &count));
        assert(count == n);
        checked(bpf_program__set_ebpfos_field_accesses(p, rows + used, count));
        used += count;
        checked(bpf_program__set_log_buf(p, verifier_log, sizeof(verifier_log)));
        checked(bpf_program__set_log_level(p, 1));
    }
    int error = bpf_object__load(object);
    if (error) {
        fputs(verifier_log, stderr);
        return -error;
    }
    bpf_object__for_each_program(p, object) profile(p);
    auto runs = [](const char *name) {
        return profile(bpf_object__find_program_by_name(object, name)).run_cnt;
    };
    int stats = checked(bpf_enable_stats(BPF_STATS_RUN_TIME));
    auto *link = bpf_map__attach_struct_ops(bpf_object__find_map_by_name(object, "field_ops"));
    assert(link && !libbpf_get_error(link));
    alarm(20);
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    socklen_t len = sizeof(addr);
    int listener = checked(socket(AF_INET, SOCK_STREAM, 0));
    checked(bind(listener, (sockaddr *)&addr, len));
    checked(getsockname(listener, (sockaddr *)&addr, &len));
    checked(listen(listener, 1));
    auto connection = [&](const char *algorithm) {
        int fd = checked(socket(AF_INET, SOCK_STREAM, 0));
        checked(setsockopt(fd, IPPROTO_TCP, TCP_CONGESTION, algorithm, strlen(algorithm)));
        int mss = 1024;
        if (reno) checked(setsockopt(fd, IPPROTO_TCP, TCP_MAXSEG, &mss, sizeof(mss)));
        checked(connect(fd, (sockaddr *)&addr, len));
        char name[16];
        socklen_t size = sizeof(name);
        checked(getsockopt(fd, IPPROTO_TCP, TCP_CONGESTION, name, &size));
        assert(!strcmp(name, algorithm));
        return std::pair{fd, checked(accept(listener, nullptr, nullptr))};
    };
    auto [sender, peer] = connection("field_test");
    auto initial = sample(sender);
    // Dropping data forces genuine loss. Dropping the first ACK instead
    // lets the peer report a duplicate after retransmission and trigger undo.
    auto loss = [&](int tx, int rx, bool drop_ack) {
        int blocked = drop_ack ? tx : rx;
        sock_filter drop = BPF_STMT(BPF_RET | BPF_K, 0);
        sock_fprog filter = {1, &drop};
        checked(setsockopt(blocked, SOL_SOCKET, SO_ATTACH_FILTER, &filter, sizeof(filter)));
        assert(send(tx, "x", 1, 0) == 1);
        char data;
        if (drop_ack) assert(recv(rx, &data, 1, 0) == 1 && data == 'x');
        else while (!runs("threshold")) usleep(1000);
        checked(setsockopt(blocked, SOL_SOCKET, SO_DETACH_FILTER, &filter, sizeof(filter)));
        if (drop_ack) while (sample(tx).tcpi_unacked) usleep(1000);
        else assert(recv(rx, &data, 1, 0) == 1 && data == 'x');
    };
    loss(sender, peer, reno);
    auto info = sample(sender);
    fprintf(stderr, "threshold=%llu undo=%llu retrans=%u ssthresh=%u\n",
            runs("threshold"), runs("undo"), info.tcpi_total_retrans, info.tcpi_snd_ssthresh);
    assert(runs("threshold") && info.tcpi_total_retrans);
    if (reno) {
        assert(runs("undo") && info.tcpi_snd_cwnd >= initial.tcpi_snd_cwnd);
    } else {
        fprintf(stderr, "init=%llu state=%llu tx=%llu\n",
                runs("initialize"), runs("state"), runs("tx_start"));
        assert(runs("initialize") && runs("state") && runs("tx_start"));
        unsigned expected = initial.tcpi_snd_cwnd * 717 / 1024;
        assert(info.tcpi_snd_ssthresh == (expected < 2 ? 2 : expected));
    }
    // Queue enough data to make the sender cwnd limited.
    static char payload[256 * 1024];
    assert(send(sender, payload, sizeof(payload), 0) == sizeof(payload));
    assert(recv(peer, payload, sizeof(payload), MSG_WAITALL) == sizeof(payload));
    auto recovered = sample(sender);
    fprintf(stderr, "growth=%llu cwnd=%u->%u\n", runs("grow_window"),
            info.tcpi_snd_cwnd, recovered.tcpi_snd_cwnd);
    assert(runs("grow_window") && recovered.tcpi_snd_cwnd > info.tcpi_snd_cwnd);
    if (!reno) {
        fprintf(stderr, "acked=%llu\n", runs("acknowledge"));
        assert(runs("acknowledge"));
        auto [tx, rx] = connection("field_test");
        auto before = runs("undo");
        loss(tx, rx, true);
        auto after = runs("undo");
        fprintf(stderr, "cubic undo=%llu\n", after - before);
        assert(sample(tx).tcpi_total_retrans && after > before);
        close(rx);
        close(tx);
    }
    close(peer);
    close(sender);
    close(stats);
    {
        const char *native = reno ? "reno" : "cubic";
        // Compare steady-state transfers without collecting execution counters.
        using namespace std::chrono;
        auto transfer = [&](const char *algorithm) {
            auto [fd, rx] = connection(algorithm);
            char block[4096];
            auto batch = [&](int count) {
                while (count--) {
                    assert(send(fd, payload, sizeof(block), 0) == sizeof(block));
                    assert(recv(rx, block, sizeof(block), MSG_WAITALL) == sizeof(block));
                }
            };
            batch(512);
            auto start = steady_clock::now();
            batch(8192);
            auto ns = duration_cast<nanoseconds>(steady_clock::now() - start).count();
            assert(!memcmp(block, payload, sizeof(block)) && !sample(fd).tcpi_total_retrans);
            close(rx);
            close(fd);
            return ns;
        };
        for (int trial = 0; trial < 16; ++trial) {
            auto first = transfer(trial % 2 ? "field_test" : native);
            auto second = transfer(trial % 2 ? native : "field_test");
            if (trial % 2) std::swap(first, second);
            fprintf(stderr, "pair %d native_ns %ld safe_ns %ld\n", trial, first, second);
        }
    }
    close(listener);
    checked(bpf_link__destroy(link));
    bpf_object__close(object);
    btf__free(types);
}
""")
    prefix = 'tcp_sock.inet_conn.icsk_ca_priv'
    image = request.config.getoption('--kernel-image')
    window = 'tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt'
    grants = [('exact', window)] if reno else [
        ('default', ''), ('array', f'{prefix},tcp_sock.snd_nxt'),
        ('socket', f'{prefix},tcp_sock.snd_ssthresh,{window}'),
        ('exact', f'{prefix},tcp_sock.snd_ssthresh,{window},linux_mib.mibs')]
    for label, fields in grants:
        launch = 'set -e\n/bin/busybox ip link set lo up\n'
        # Let the retransmission timeout fire before any tail loss probe.
        launch += 'echo 0 >/proc/sys/net/ipv4/tcp_early_retrans\n'
        files = {'loader': tmp_path/'loader', 'callbacks.o': obj}
        if label == 'array':
            files['case-6.o'] = tmp_path/'case-6.o'
            launch += '/loader control >/output/control.csv\n'
        cases = (['partial'] if label == 'exact' else []) + ['reno' if reno else 'full']
        if not reno and label == 'exact':
            cases.append('missing')
        for case in cases:
            args = ('reno' if reno else '') + (f' {case}' if case in ('partial', 'missing') else '')
            launch += (f'rc=0; /loader {args} '
                       f'2>/output/{case}.log || rc=$?; echo $rc >/output/{case}.rc\n')
        guest(tmp_path/label, out, image.resolve(), files,
              launch, label, kernel_args=(f'ebpfos_safe_writes={fields} ' if fields else '') +
              'ebpfos_safe_warn_once=' + ','.join(warnings),
              memory_mib=512, retire_staging=True)
        if label == 'array':
            with gzip.open(out/label/'control.csv.gz', 'rt') as stream:
                assert stream.read().strip() == f'control,0,{-errno.EACCES}'
            with gzip.open(out/label/'safe-control.verifier.gz', 'rt') as stream:
                assert 'no write support to tcp_sock' in stream.read()
        for case in cases:
            rc = int(gzip.decompress((out/label/f'{case}.rc.gz').read_bytes()))
            log = gzip.decompress((out/label/f'{case}.log.gz').read_bytes()).decode()
            if label != 'exact' or case in ('partial', 'missing'):
                assert rc == errno.EACCES and 'write to non-allowlisted shared field' in log, log[-1500:]
                owner = 'grow_window' if reno else ('threshold' if case == 'partial' else 'initialize')
                if label == 'socket' or case == 'missing':
                    owner = 'acknowledge'
                assert owner in log, log[-1500:]
            else:
                assert rc == 0, log[-1500:]
                assert 'growth=' in log and 'threshold=' in log
                assert sum(line.startswith('pair ') for line in log.splitlines()) == 16
