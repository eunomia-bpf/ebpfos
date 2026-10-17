#!/usr/bin/env python3
"""Exercise consumer completion after a guest exits before the first poll."""
import ast
import io
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONSUMERS = (
    'experiments/v-verifier/closure_fixture_kvm.py',
    'experiments/v-verifier/run-assembly-calls.py',
    'experiments/v-verifier/run-scalar-differential.py',
    'experiments/v-verifier/run-list-closures.py',
)


class FinishedGuest:
    """Host diagnostic only: completed serial output, already exited."""
    returncode = 0
    host_reclaimed = False

    def __init__(self, argv, *, timeout, stdout, **kwargs):
        stdout.write('V_CPUS=4\nCASE 0 0 1\nV_CLOSURE_RC=0\nV_SCALAR_RC=0\n')
        stdout.flush()

    def poll(self):
        return self.returncode

    def shutdown(self):
        return self.returncode


class ConsumerCompletion(unittest.TestCase):
    def test_completed_output_survives_early_guest_exit(self):
        for consumer in CONSUMERS:
            with self.subTest(consumer=consumer), tempfile.TemporaryDirectory() as directory:
                # Run the actual launch/collection tail without its compiler
                # setup or QEMU. This is not a compiler or KVM execution claim.
                tree = ast.parse((ROOT / consumer).read_text(), filename=consumer)
                guest = next(node for node in ast.walk(tree)
                             if isinstance(node, ast.FunctionDef)
                             and node.name in ('guest', 'run_guest'))
                launch = next(index for index, node in enumerate(guest.body)
                              if isinstance(node, ast.With) and any(
                                  isinstance(call, ast.Call)
                                  and isinstance(call.func, ast.Name)
                                  and call.func.id == 'GuestProcess'
                                  for call in ast.walk(node)))
                function = ast.FunctionDef(
                    name='collect',
                    args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[],
                                       kw_defaults=[], defaults=[]),
                    body=[node for node in guest.body[:launch]
                          if isinstance(node, ast.Assign) and any(
                              isinstance(target, ast.Name)
                              and target.id in ('completed', 'complete')
                              for target in node.targets)] + guest.body[launch:],
                    decorator_list=[])
                module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
                out = Path(directory)
                namespace = dict(GuestProcess=FinishedGuest, argv=['host-diagnostic'],
                                 ROOT=ROOT, root=ROOT, time=time,
                                 subprocess=SimpleNamespace(STDOUT=-2), json=json,
                                 mode='native', out=out, run=out,
                                 path=out / 'serial', log_path=out / 'serial',
                                 entry={}, row={}, commands=[], record=lambda: None,
                                 completed=False, complete=False,
                                 a=SimpleNamespace(out=out, cases=1))
                exec(compile(module, consumer, 'exec'), namespace)
                self.assertEqual(namespace['collect'](), ['CASE 0 0 1'])
                status = out / 'native-guest-status.json'
                if status.exists():
                    data = json.loads(status.read_text())
                    self.assertTrue(data['completed_marker'])
                    self.assertFalse(data['host_stopped_after_marker'])
                    self.assertFalse(data['host_reclaimed'])
                for data in (namespace['entry'], namespace['row']):
                    if data:
                        self.assertFalse(data.get('host_stopped_after_marker',
                                                  data.get('stopped_after_marker')))
                        self.assertFalse(data['host_reclaimed'])


class PrototypeCleanup(unittest.TestCase):
    def check_collection_error(self, consumer):
        # Execute the actual controller block. A serial-read failure must still
        # hand cleanup to the owned launcher, including its kill escalation.
        tree = ast.parse((ROOT / consumer).read_text(), filename=consumer)
        launch = min((node for node in ast.walk(tree)
                      if isinstance(node, ast.With) and any(
                          isinstance(call, ast.Call)
                          and isinstance(call.func, ast.Name)
                          and call.func.id == 'GuestProcess'
                          for call in ast.walk(node))),
                     key=lambda node: node.end_lineno - node.lineno)
        guests = []

        class Guest:
            def __init__(self, *args, **kwargs):
                self.cleaned = False
                guests.append(self)

            def poll(self):
                return None

            def shutdown(self):
                self.cleaned = True

        class FailedSerial:
            def open(self, mode):
                if mode == 'wb':
                    return io.BytesIO()
                raise OSError('serial collection failed')

            def read_bytes(self):
                raise OSError('serial collection failed')

            def stat(self):
                return SimpleNamespace(st_size=0)

        serial = FailedSerial()
        namespace = dict(GuestProcess=Guest, argv=[], args=[], time=time,
                         subprocess=SimpleNamespace(STDOUT=-2),
                         serial=serial, log=serial)
        module = ast.fix_missing_locations(ast.Module(body=[launch], type_ignores=[]))
        with self.assertRaisesRegex(OSError, 'serial collection failed'):
            exec(compile(module, consumer, 'exec'), namespace)
        self.assertEqual(len(guests), 1)
        self.assertTrue(guests[0].cleaned)

    def test_native_family_collection_error(self):
        self.check_collection_error('experiments/proto/archive/native-abi/rep-movs-fault-side/run.py')

    def test_source_load_collection_error(self):
        self.check_collection_error('experiments/proto/archive/native-abi/zone-order-call-boundary/run.py')


if __name__ == '__main__':
    unittest.main()
