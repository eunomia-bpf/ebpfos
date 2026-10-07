"""Bounded protocol diagnostic, never runtime dispatch or a proof."""
from dataclasses import dataclass, field
from copy import deepcopy


@dataclass
class Model:
    epoch: int = 0
    phase: str = 'open'
    # Layout 0: total, cursor. Layout 1: cursor, added-default, total.
    layout: int = 0
    state: tuple = (0, 0)
    links: dict = field(default_factory=lambda: {'entry': 0, 'callee': 0})
    ledger: dict = field(default_factory=lambda: {'timer': 0, 'wait': 0})
    # Observed frames model a quiescence certificate, not per-call accounting.
    frames: dict = field(default_factory=dict)
    waits: dict = field(default_factory=dict)
    output: list = field(default_factory=list)
    next_operation: int = 0
    prepared: object = None

    def abstract(self):
        total, cursor = self.state if self.layout == 0 else (self.state[2], self.state[0])
        return total, cursor, tuple(self.output), tuple(sorted(self.waits.items()))

    def enter(self, task):
        assert self.phase == 'open' and task not in self.frames
        self.next_operation += 1
        self.frames[task] = (self.epoch, self.next_operation, 0)

    def step(self, task):
        version, operation, progress = self.frames[task]
        assert version == self.links['callee'] == self.epoch  # no torn segment
        total, cursor = self.abstract()[:2]
        self.output.append((operation, progress))
        total += 1; cursor += 1
        self.state = (total, cursor) if self.layout == 0 else (cursor, 0, total)
        self.frames[task] = (version, operation, progress + 1)

    def leave(self, task):
        del self.frames[task]

    def wait(self, task):
        _, operation, progress = self.frames.pop(task)
        self.waits[task] = (operation, progress)

    def resume(self, task):
        assert self.phase == 'open' and task not in self.frames
        operation, progress = self.waits.pop(task)
        self.frames[task] = (self.epoch, operation, progress)

    def close(self):
        assert self.phase == 'open'
        self.phase = 'drain'

    def prepare(self, layout, admitted=True):
        assert self.phase == 'drain' and not self.frames and admitted
        total, cursor = self.abstract()[:2]
        state = (total, cursor) if layout == 0 else (cursor, 0, total)
        self.prepared = (layout, state)
        self.phase = 'prepared'

    def commit(self):
        assert self.phase == 'prepared' and not self.frames
        before = self.abstract()
        self.layout, self.state = self.prepared
        self.epoch += 1
        self.links = {key: self.epoch for key in self.links}
        self.ledger = {key: self.epoch for key in self.ledger}
        self.prepared = None
        self.phase = 'open'
        assert self.abstract() == before

    def abort(self):
        assert self.phase in ('drain', 'prepared')
        self.prepared = None
        self.phase = 'open'

    def key(self):
        return repr((self.epoch,self.phase,self.layout,self.state,self.links,
                     self.ledger,self.frames,self.waits,self.output,self.prepared))


def schedules():
    """All interleavings of two outstanding old calls with one switch."""
    initial = Model(); initial.enter('a'); initial.enter('b'); initial.close()
    pending = [initial]; seen = set(); finished = []
    while pending:
        model = pending.pop()
        if model.key() in seen: continue
        seen.add(model.key())
        if model.epoch == 1:
            finished.append(model); continue
        for task, (_, _, progress) in list(model.frames.items()):
            next_model = deepcopy(model)
            if progress == 0: next_model.step(task)
            else: next_model.leave(task)
            pending.append(next_model)
        if not model.frames:
            next_model = deepcopy(model)
            if model.phase == 'drain': next_model.prepare(1)
            else: next_model.commit()
            pending.append(next_model)
    return len(seen), finished
