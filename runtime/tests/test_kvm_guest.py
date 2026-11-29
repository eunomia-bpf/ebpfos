#!/usr/bin/env python3
"""Host diagnostics for console inactivity, parent death and group cleanup."""
import os
from pathlib import Path
import signal
import shlex
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.kvm_guest import GuestProcess


def alive(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().split(') ', 1)[1][0] != 'Z'
    except (FileNotFoundError, ProcessLookupError):
        return False


def until(predicate, seconds=10):
    deadline = time.monotonic() + seconds
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError('lifecycle condition timed out')
        time.sleep(.02)


def pid_record_ready(path):
    try:
        return path.read_text().endswith('\n')
    except FileNotFoundError:
        return False


class GuestLifecycle(unittest.TestCase):
    def test_controller_sigkill(self):
        from tools.kvm_guest import run_guests
        def terminate_controller(arm):
            with tempfile.TemporaryDirectory() as tmp:
                pidfile = Path(tmp) / 'pid'
                controller_code = (
                    'import sys,time; from pathlib import Path; '
                    f'sys.path.insert(0,{str(Path(__file__).resolve().parents[2])!r}); '
                    'from tools.kvm_guest import GuestProcess; '
                    f'p=GuestProcess([sys.executable,"-c",'
                    f'"import os,time; from pathlib import Path; Path({str(pidfile)!r}).write_text(str(os.getpid()) + chr(10)); time.sleep(60)"],timeout=60); '
                    'p.wait()')
                controller = subprocess.Popen([sys.executable, '-c', controller_code])
                try:
                    until(lambda: pid_record_ready(pidfile))
                    guest_pid = int(pidfile.read_text())
                    # The console watcher is the direct parent of the guest.
                    timeout_pid = int(Path(f'/proc/{guest_pid}/status').read_text().split('PPid:')[1].split()[0])
                    controller.kill(); controller.wait(timeout=5)
                    until(lambda: not alive(guest_pid) and not alive(timeout_pid))
                finally:
                    if controller.poll() is None:
                        controller.kill(); controller.wait()
        with tempfile.TemporaryDirectory() as receipts:
            run_guests(['controller'], terminate_controller, jobs=1,
                       receipt=Path(receipts)/'arms.json.gz')

    def test_shell_controller_sigkill(self):
        # Transport is a launcher prefix. The child's own option with the
        # same spelling must survive both controller links unchanged.
        from unittest.mock import patch
        from tools.kvm_guest import cli, guest_export, owned_exec
        for transport in ('serial', 'ram', 'compare', '', 'future-channel'):
            script = guest_export(transport=transport)
            self.assertEqual('/wk-export ' in script, transport != 'serial')
            if transport != 'serial':
                self.assertEqual(script.index('echo RT_COMPONENT_RESULTS_BEGIN') < script.index('/wk-export '),
                                 transport == 'compare')
            child = ['qemu-system-x86_64', '--export-transport', 'child-value']
            for mode, suffix in [('--timeout', ['60', *child]),
                                 ('--idle-timeout', ['60', '1234', *child]),
                                 ('--owned-exec', ['1234', *child]),
                                 ('--owned-exec-direct', ['1234', *child])]:
                with patch('sys.argv', ['kvm_guest', '--export-transport', transport, mode, *suffix]), \
                        patch('tools.kvm_guest.owned_exec') as execute:
                    cli()
                self.assertEqual(execute.call_args.args[1], child)
                self.assertEqual(execute.call_args.kwargs['export_transport'], transport)
            # Stop before any real QEMU/export preparation, while exercising
            # the final owner's handoff to the shared transport implementation.
            with patch('tools.kvm_guest.os.getppid', return_value=1234), \
                    patch('tools.kvm_guest.ctypes.CDLL') as library, \
                    patch('tools.kvm_guest.memory.prepare', return_value=('prepared',)) as prepare, \
                    patch('tools.kvm_guest.memory.supervise', return_value=0):
                library.return_value.prctl.return_value = 0
                with self.assertRaises(SystemExit):
                    owned_exec(1234, child, export_transport=transport)
                prepare.assert_called_once_with(child, transport=transport)
        with patch('sys.argv', ['kvm_guest', '--owned-exec', '1234', 'child']), \
                patch('tools.kvm_guest.owned_exec') as execute:
            cli()
        self.assertEqual(execute.call_args.kwargs['export_transport'], 'ram')
        self.assertEqual(guest_export(), guest_export(transport='serial'))
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            code = ('import os,sys,time; from pathlib import Path; '
                    'assert sys.argv[1:]==["--export-transport","child-value"]; '
                    f'Path({str(pidfile)!r}).write_text(str(os.getpid()) + chr(10)); '
                    'time.sleep(60)')
            argv = [sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest/__init__.py'),
                    '--export-transport', 'compare', '--timeout', '60',
                    sys.executable, '-c', code, '--export-transport', 'child-value']
            # The trailing command keeps the shell as the real controller.
            controller = subprocess.Popen(['sh', '-c', shlex.join(argv) + '; :'])
            try:
                until(lambda: pid_record_ready(pidfile))
                guest_pid = int(pidfile.read_text())
                timeout_pid = int(Path(f'/proc/{guest_pid}/status').read_text()
                                  .split('PPid:')[1].split()[0])
                controller.kill(); controller.wait(timeout=5)
                until(lambda: not alive(guest_pid) and not alive(timeout_pid))
            finally:
                if controller.poll() is None:
                    controller.kill(); controller.wait()

        with GuestProcess([sys.executable, '-c', 'import time; time.sleep(60)'],
                          timeout=.2, export_transport='serial', stdout=subprocess.PIPE) as silent:
            silent.communicate(timeout=5)
        self.assertEqual(silent.returncode, 124)

    def test_cleanup_signals_guest_group(self):
        # Optional caller observation must resume a stopped guest even when
        # its stack is unreadable. ORC CALL offsets, rather than scanning
        # stack words, select the return address; exception frames stay unknown.
        from tools.kvm_guest.rip_sampler import OrcCaller,TaskContext, sample_rips
        from unittest.mock import patch
        import threading
        base = 0xffffffff81000000
        caller = OrcCaller.__new__(OrcCaller)
        caller.rows = [(base,(16,0,3,2)), (base+32,(8,0,4,2)), (base+64,(8,0,3,3)),
                       (base+96,(16,0,9,2)), (base+128,(16,0,10,2))]
        caller.starts = [row[0] for row in caller.rows]
        caller.text_ranges = [(base,base+256)]
        regs = dict(RIP=base+8,RSP=0xffff888000001000,RBP=0xffff888000001080)
        memory = {regs['RSP']+8:base+100,regs['RBP']:base+120}
        self.assertEqual(caller.caller(regs,memory.__getitem__)['call_site'],base+99)
        self.assertEqual(caller.caller(dict(regs,RIP=base+40),memory.__getitem__)['call_site'],base+119)
        self.assertEqual(caller.caller(dict(regs,RIP=base+72),memory.__getitem__)['status'],'not_call_frame')
        self.assertEqual(caller.caller(dict(regs,RIP=0x401000),memory.__getitem__)['status'],'outside_image_text')
        memory.update({regs['RSP']:regs['RSP']+256, regs['RSP']+264:base+200,
                       regs['RBP']+16:regs['RSP']+512, regs['RSP']+504:base+220})
        self.assertEqual(caller.caller(dict(regs,RIP=base+100),memory.__getitem__)['call_site'],base+199)
        self.assertEqual(caller.caller(dict(regs,RIP=base+140),memory.__getitem__)['call_site'],base+219)
        relocated = dict(regs,RIP=base+8+0x200000)
        shifted_memory = dict(memory);shifted_memory[regs['RSP']+8] = base+100+0x200000
        self.assertEqual(caller.caller(relocated,shifted_memory.__getitem__,0x200000)['call_site'],base+99+0x200000)
        commands = []
        gs=0xffff888000010000;task=0xffff888000020000
        context=TaskContext.__new__(TaskContext)
        context.context=dict(percpu_offset=32,comm_offset=16,pid_offset=0,tgid_offset=4,
            cgroups_offset=40,dfl_cgrp_offset=8,kn_offset=16,id_offset=24)
        task_memory={gs+32:task,task:123|(120<<32),task+8:0,task+16:int.from_bytes(b'cc1\0\0\0\0\0','little'),
            task+24:0,task+40:task+256,task+264:task+512,task+528:task+768,task+792:271}
        task_bytes={address+i:byte for address,value in task_memory.items()
                    for i,byte in enumerate(value.to_bytes(8,'little'))}
        class Monitor:
            def __init__(self,path): pass
            def command(self,name,arguments=None):
                commands.append(name)
                if name == 'human-monitor-command':
                    if arguments['command-line'].startswith('info'):
                        return ('CPU#0\nRIP=%016x RSP=%016x RBP=%016x\nGS =0000 %016x\n' %
                                (regs['RIP'],regs['RSP'],regs['RBP'],gs))
                    if arguments['command-line'].startswith('x '):
                        fields=arguments['command-line'].split();address=int(fields[-1],16)
                        size=int(fields[1][1:-2])
                        if all(address+i in task_bytes for i in range(size*8)):
                            return '%016x: '%address+' '.join('0x%016x'%int.from_bytes(
                                bytes(task_bytes[address+8*i+j]for j in range(8)),'little')for i in range(size))
                        return 'Cannot access memory'
                    return ''
            def close(self): commands.append('close')
        samples, records, diagnostic = [], [], {}
        with patch('tools.kvm_guest.memory.QMP',Monitor):
            sample_rips('unused',1,0,samples,threading.Event(),0,
                        caller=caller,slide=[0],records=records,diagnostics=diagnostic,task=context)
        self.assertEqual(samples,[regs['RIP']])
        self.assertEqual(records[0]['caller']['status'],'read_error')
        self.assertEqual(commands[-2:],['cont','close'])
        self.assertEqual(diagnostic['rounds'],1)
        self.assertEqual(records[0]['task_comm'],'cc1')
        self.assertEqual(records[0]['task_pid'],123)
        self.assertEqual(records[0]['task_tgid'],120)
        self.assertEqual(records[0]['task_cgroup_id'],271)
        # Equal-per-CPU QMP samples cannot be scaled by unmatched scheduler
        # runtime spans into per-fork time. Keep unresolved samples in the
        # denominator and show only the observed caller-share difference.
        from experiments.perf.attribution.compare import caller_rows
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'callers.csv').write_text('symbol,caller,samples\nleaf,parent,10\n')
            native = dict(folder=folder,all_samples=100,iterations=1,host_vcpu_runtime_ns=10**12)
            aot = dict(native,all_samples=200,host_vcpu_runtime_ns=10**18)
            row, = caller_rows(native,aot)
            self.assertEqual(row['native_all_cpu_sample_fraction'],.1)
            self.assertEqual(row['aot_all_cpu_sample_fraction'],.05)
            self.assertEqual(row['all_cpu_sample_fraction_difference'],-.05)
            self.assertFalse(any('estimate' in key for key in row))
        # Empty and all-idle captures are still reports, not a fabricated
        # busy sample or an empty-table crash that stops later readers.
        from experiments.perf.attribution.compare import main as compare_profiles
        import contextlib, io, json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folders = [root/'native',root/'aot']
            for folder in folders:
                folder.mkdir()
                (folder/'rips.csv').write_text('symbol,samples\n')
                (folder/'elapsed.txt').write_text('no timed observations\n')
                (folder/'callers.csv').write_text('symbol,caller,samples\n')
                (folder/'caller-status.json').write_text('{}\n')
            args = ['compare','--native',str(folders[0]),'--aot',str(folders[1]),
                    '--out',str(root/'comparison'),'--callers']
            def report():
                with patch('sys.argv',args), contextlib.redirect_stdout(io.StringIO()):
                    compare_profiles()
                return json.loads((root/'comparison/summary.json').read_text())
            self.assertEqual(report()['native']['busy_samples'],0)
            (folders[0]/'rips.csv').write_text('symbol,samples\ndefault_idle,100\n')
            (folders[1]/'rips.csv').write_text('symbol,samples\nleaf,10\n')
            (folders[1]/'callers.csv').write_text('symbol,caller,samples\nleaf,parent,10\n')
            result = report()
            self.assertEqual(result['native']['busy_samples'],0)
            self.assertEqual(result['aot']['busy_samples'],10)
            self.assertIsNone(result['top'][0]['native_percent'])
            self.assertIsNone(result['top'][0]['difference'])
            from experiments.perf.attribution.compare import profile_report
            with contextlib.redirect_stdout(io.StringIO()):
                profile_report(folders[0], root/'single', callers=True)
            single = json.loads((root/'single/summary.json').read_text())
            self.assertEqual(single['busy_samples'], 0)
            self.assertEqual(single['top'], [])
            (folders[1]/'rips.csv').write_text('symbol,samples\ndefault_idle,90\nleaf,10\n')
            with contextlib.redirect_stdout(io.StringIO()):
                profile_report(folders[1], root/'single', callers=True)
            single = json.loads((root/'single/summary.json').read_text())
            self.assertEqual(single['top'][0]['all_cpu_sample_fraction'], .1)
            self.assertEqual(single['top'][0]['busy_sample_fraction'], 1)
            self.assertNotIn('native', single)
            # Aggregate before rounding: twenty one-sample symbols are 0.02%
            # of 100,000 busy samples even when each displayed row rounds to 0.
            for prefix, folder in zip(('native-only-', 'aot-only-'), folders):
                histogram = ['symbol,samples', 'default_idle,4000', 'shared,99980',
                             *(f'{prefix}{index},1' for index in range(20))]
                (folder/'rips.csv').write_text('\n'.join(histogram)+'\n')
                (folder/'callers.csv').write_text('symbol,caller,samples\n')
            result = report()
            self.assertEqual(result['native']['busy_samples'], 100000)
            self.assertEqual(result['aot']['busy_samples'], 100000)
            self.assertEqual(result['compiled_only_symbols'], 20)
            self.assertEqual(result['compiled_only_percent'], .02)
            self.assertEqual(result['native_only_percent'], .02)
        from experiments.perf.realtime.run import launch
        config = json.loads((Path(__file__).resolve().parents[2]/'experiments/perf/realtime/config.json').read_text())
        tools = launch(config, 2, tools_only=True)
        self.assertNotIn('ip link set lo up', tools)
        self.assertIn('-i1000', tools)
        self.assertIn('ip link set lo up', launch(config, 2))
        subprocess.run(['sh', '-n'], input=tools, text=True, check=True)
        # Preserve the rate observer's real status independently of the
        # command-completion summary, even when it produces no rates.
        from experiments.perf.realtime import run as realtime
        import gzip
        with tempfile.TemporaryDirectory() as tmp:
            for code in (23, 0):
                output = Path(tmp)/str(code)
                def observe(_tree, output, _image, _config, _cpus, _files, script, **_options):
                    command = ' /bin/busybox timeout -s INT 4 ros2 topic hz /joint_states'
                    fragment = script[script.index(command):script.index(' echo CASE_REALTIME_END')]
                    fragment = fragment.replace(command, " sh -c 'exit "+str(code)+"'")
                    subprocess.run(['sh'], input=fragment.replace('/output/', str(output)+'/'), text=True)
                    captured = output/'run'; captured.mkdir()
                    for path in output.glob('frequency.*'):
                        (captured/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
                    (captured/'controller-manager.txt.gz').write_bytes(gzip.compress(b''))
                    (output/'contention.json').write_text('{}\n')
                    return []
                with patch.object(realtime, 'ros2_runtime_files', return_value={}), \
                        patch.object(realtime, 'runtime_library_path', return_value=''), \
                        patch.object(realtime, 'execute', side_effect=observe):
                    metrics = realtime.collect_ros2(Path(tmp), Path(tmp), output,
                                                   'native', config, keep_failed=True)
                self.assertEqual(metrics['state_rate_observer_returncode'], code)
                self.assertEqual(metrics['reported_joint_state_rates_hz'], [])
                self.assertNotIn('frequency', metrics['statuses'])
            legacy = Path(tmp)/'legacy'; (legacy/'run').mkdir(parents=True)
            (legacy/'run/controller-manager.txt.gz').write_bytes(gzip.compress(b''))
            self.assertIsNone(realtime.ros2_metrics(legacy, 'native')['state_rate_observer_returncode'])
        from runtime.measure.host_contention import host_snapshot
        snapshot = host_snapshot([], include_processes=True)
        self.assertIn('STAT', snapshot['visible_processes']['stdout'].splitlines()[0])
        # Prepared consumers reach the guest with the shared executable and
        # cannot silently invoke a compiler or make while measuring.
        from experiments.perf.attribution import syscalls, run as profile_runner
        ordinary_run = subprocess.run
        def no_build(command, *args, **kwargs):
            self.assertNotIn(str(command[0]), ('make', 'clang-18'))
            if command[0] == 'taskset':
                return subprocess.CompletedProcess(command, 0)
            return ordinary_run(command, *args, **kwargs)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [(syscalls, ['--run', 'prepared']),
                     (profile_runner, ['--out', str(root/'profile'), '--image', 'aot',
                        '--workload', 'fork', '--count', '1', '--profile-seconds', '1',
                        '--fork-mapped-pages', '0', '--samples', '0'])]
            for controller, options in cases:
                with patch('sys.argv', ['consumer', '--tree', str(root), '--prepared-tools', *options]), \
                        patch.object(controller, 'record_inputs'), \
                        patch.object(controller.subprocess, 'run', side_effect=no_build), \
                        patch.object(controller, 'guest', side_effect=RuntimeError('guest boundary')) as consume:
                    with self.assertRaisesRegex(RuntimeError, 'guest boundary'):
                        controller.main()
                self.assertEqual(consume.call_args.args[3]['syscall-bench'],
                                 root/'inputs/workloads/syscall-bench')
        # Execute the userspace mapped-page diagnostic without creating a
        # kernel/build copy or another persistent benchmark binary.
        source = Path(__file__).resolve().parents[2]/'experiments/perf/attribution/syscall-bench.c'
        executable = os.memfd_create('profile-fork-controls',0)
        try:
            binary = f'/proc/self/fd/{executable}'
            subprocess.run(['clang-18','-O2','-static',str(source),'-o',binary],
                           pass_fds=(executable,),check=True,capture_output=True)
            from concurrent.futures import ThreadPoolExecutor
            def mapped(pages):
                result = subprocess.run([binary,'fork-map','8'],pass_fds=(executable,),
                    env=dict(os.environ,PROFILE_FORK_PAGES=str(pages)),
                    check=True,capture_output=True,text=True)
                self.assertTrue(result.stdout.startswith('fork-map,8,'))
                self.assertIn(f'pages={pages} bytes={pages*4096} touched=1',result.stderr)
            with ThreadPoolExecutor(max_workers=3) as workers:
                list(workers.map(mapped,(0,256,4096)))
            invalid = subprocess.run([binary,'fork-map','8'],pass_fds=(executable,),
                env=dict(os.environ,PROFILE_FORK_PAGES='invalid'),capture_output=True)
            self.assertEqual(invalid.returncode,2)
            ordinary = subprocess.run([binary,'getpid','8'],pass_fds=(executable,),
                env=dict(os.environ,PROFILE_FORK_PAGES='invalid'),check=True,capture_output=True,text=True)
            self.assertTrue(ordinary.stdout.startswith('getpid,8,'))
            self.assertNotIn('PROFILE_FORK_MAPPING',ordinary.stderr)
        finally:
            os.close(executable)
        # Active output outlives the silence allowance, including output
        # without newlines. Once it stops, the independent watcher expires.
        code = ('import os,time; '
                '[(os.write(1,b"."),time.sleep(.1)) for _ in range(12)]; '
                'time.sleep(60)')
        started = time.monotonic()
        with GuestProcess([sys.executable, '-c', code], timeout=.4,
                          stdout=subprocess.PIPE) as active:
            output, _ = active.communicate(timeout=10)
        self.assertEqual(output, b'.'*12)
        self.assertEqual(active.returncode, 124)
        self.assertGreater(time.monotonic() - started, 1.3)
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            child = GuestProcess(['sh', '-c', f'sleep 60 & echo $! > {pidfile}; wait'], timeout=60)
            try:
                until(lambda: pid_record_ready(pidfile))
                descendant = int(pidfile.read_text())
                child.terminate(); child.wait(timeout=5)
                until(lambda: not alive(descendant))
            finally:
                if child.poll() is None:
                    child.kill(); child.wait()

    def test_watcher_ends_a_talking_guest_when_a_foreign_owner_ends(self):
        """The watcher watches the owner it is given, not only its own parent.

        A launcher link that forks clears the parent-death signal it inherited,
        and a queue kill takes the owner while a link of the chain stays
        alive, so a guest that keeps talking held its 6 GiB to the full
        silence allowance (1075, 1141 and 1208, for up to forty minutes).
        """
        from tools.kvm_guest import console_watch
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            # A foreign owner: not this process, not its parent, and it outlives
            # nothing else here. The guest never falls silent, so only the owner
            # check can end it.
            owner = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
            code = ('import os,time\n'
                    f'open({str(pidfile)!r},"w").write(str(os.getpid())+chr(10))\n'
                    'while True:\n'
                    ' os.write(1,b".");time.sleep(.1)\n')
            result = {}
            import threading
            watcher = threading.Thread(target=lambda: result.setdefault(
                'rc', console_watch([sys.executable, '-c', code], 60, owner=owner.pid)), daemon=True)
            watcher.start()
            try:
                until(lambda: pid_record_ready(pidfile))
                guest = int(pidfile.read_text())
                assert alive(guest)
                owner.kill(); owner.wait(timeout=5)
                until(lambda: not alive(guest), seconds=5)
                watcher.join(timeout=5)
                self.assertEqual(result.get('rc'), 137)
            finally:
                if owner.poll() is None:
                    owner.kill(); owner.wait()
