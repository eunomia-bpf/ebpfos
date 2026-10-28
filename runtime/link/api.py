"""The component library used by the RT command and experiments.

Components discovers Linux declarations. ComponentVersion and ComponentLink
use BPF objects, libbpf skeletons, program fds and entry links. Session retains
the object-view interface for replay on its recorded older kernel images.
"""
import json
from pathlib import Path
from runtime.link.components import Components
from runtime.link.component_version import ComponentVersion, ComponentLink
from runtime.link.native_component import NativeComponent


class Session:
    """Build a session of link, select, workload, unlink and status commands."""

    def __init__(self):
        self.commands = []

    def baseline(self, function, source):
        self.commands.append(dict(op='baseline', function=function, source=str(source)))
        return self

    def link(self, name, bindings, *, backend, **options):
        self.commands.append(dict(op='prepare', name=name, bindings=bindings, backend=backend, **options))
        return self

    def select(self, name=None):
        self.commands.append(dict(op='select', **({'name': name} if name is not None else {})))
        return self

    def execute(self, argv, **options):
        self.commands.append(dict(op='exec', argv=list(argv), **options))
        return self

    def spawn(self, name, argv, **options):
        self.commands.append(dict(op='spawn', id=name, argv=list(argv), **options))
        return self

    def join(self, name):
        self.commands.append(dict(op='join', id=name))
        return self

    def revoke(self, name):
        self.commands.append(dict(op='revoke', name=name))
        return self

    def unlink(self, name, *, retirement_wait_ms=0):
        self.commands.append(dict(op='close_view', name=name, **(
            {'retirement_wait_ms': retirement_wait_ms} if retirement_wait_ms else {})))
        return self

    def status(self, name, **options):
        self.commands.append(dict(op='status', name=name, **options))
        return self

    def write(self, path):
        path = Path(path)
        path.write_text(json.dumps(dict(commands=self.commands), indent=2) + '\n')
        return path

    def run(self, *, work, **configuration):
        """Build and boot via the command's implementation, without a subprocess."""
        from runtime.process.object_link import run_session
        work = Path(work)
        work.mkdir(parents=True, exist_ok=True)
        return run_session(work=work, plan=self.write(work/'session-plan.json'), **configuration)
