"""Finite switching diagnostic with parked events, never a product runtime.

Two old task calls, one restartable wait, and one timer firing. Explicit
operation IDs belong to this test's input source, not per-call accounting.
Frames stand for a supplied quiescence certificate, not its implementation.
"""
from copy import deepcopy
from dataclasses import dataclass, field


SLOTS = ('entry', 'callee', 'timer', 'wait')
EVENTS = ('wake', 'timer')
EXPECTED_OUTPUT = {(1, 0), (1, 1), (2, 0), (3, 0)}


@dataclass
class EventModel:
    epoch: int = 0
    phase: str = 'drain'
    layout: int = 0
    state: tuple = (17, 31)
    bindings: dict = field(default_factory=lambda: dict.fromkeys(SLOTS, 0))
    frames: dict = field(default_factory=lambda: {'a': (0, 1, 0), 'b': (0, 2, 0)})
    waits: dict = field(default_factory=dict)
    output: tuple = ()
    arrived: frozenset = frozenset()
    queue: tuple = ()
    delivered: frozenset = frozenset()
    ready: bool = False
    parked_once: bool = False
    backward_started: bool = False
    failed: str = ''
    snapshot: object = None
    draft_registration: object = None

    def retained(self):
        return self.state if self.layout == 0 else (self.state[2], self.state[0])

    def set_retained(self, total, cursor):
        self.state = (total, cursor) if self.layout == 0 else (cursor, 0, total)

    def check(self):
        # Every external arrival remains queued or has exactly one delivery.
        assert set(self.queue) <= set(EVENTS)
        assert len(self.queue) == len(set(self.queue))
        assert not set(self.queue) & self.delivered
        assert self.arrived == set(self.queue) | self.delivered
        assert len(self.output) == len(set(self.output))
        assert set(self.output) <= EXPECTED_OUTPUT
        assert self.retained() == (17 + sum(op * 100 + progress + 1 for op, progress in self.output),
                                  31 + len(self.output))
        if self.phase == 'open':
            assert set(self.bindings.values()) == {self.epoch}
            assert self.layout == (1 if self.epoch == 1 else 0)
            assert self.snapshot is None and self.draft_registration is None
        if self.phase in ('prepared', 'migrated', 'patching'):
            assert not self.frames and self.snapshot is not None
            assert self.draft_registration == self.epoch + 1
        for version, operation, progress in self.frames.values():
            assert version == self.epoch == self.bindings['callee']
            assert operation in (1, 2, 3)
            assert 0 <= progress <= (2 if operation == 1 else 1)
        assert not (set(self.frames) & set(self.waits))
        assert all(value == (1, 1) for value in self.waits.values())

    def arrive(self, event):
        assert event in EVENTS and event not in self.arrived
        self.arrived = self.arrived | {event}
        # Stable registration identity only: do not capture an old code address.
        self.queue += (event,)

    def deliver(self):
        assert self.phase == 'open' and self.queue
        event, *rest = self.queue
        self.queue = tuple(rest)
        assert event not in self.delivered
        self.delivered = self.delivered | {event}
        if event == 'wake':
            self.ready = True
        else:
            assert 'timer' not in self.frames
            self.frames['timer'] = (self.bindings['timer'], 3, 0)

    def step(self, task):
        assert self.phase in ('open', 'drain')
        version, operation, progress = self.frames[task]
        assert version == self.epoch == self.bindings['callee']
        assert (operation, progress) not in self.output
        assert operation != 1 or progress != 1 or self.parked_once
        self.output += ((operation, progress),)
        total, cursor = self.retained()
        self.set_retained(total + operation * 100 + progress + 1, cursor + 1)
        self.frames[task] = (version, operation, progress + 1)

    def park(self):
        assert self.phase in ('open', 'drain')
        _, operation, progress = self.frames.pop('a')
        assert operation == 1 and progress == 1 and not self.parked_once
        self.parked_once = True
        self.waits['a'] = (operation, progress)

    def resume(self):
        assert self.phase == 'open' and self.ready
        operation, progress = self.waits.pop('a')
        self.frames['a'] = (self.bindings['wait'], operation, progress)

    def leave(self, task):
        assert self.phase in ('open', 'drain')
        _, operation, progress = self.frames[task]
        assert progress == (2 if operation == 1 else 1)
        del self.frames[task]

    def close_back(self):
        assert self.phase == 'open' and self.epoch == 1 and not self.backward_started
        self.backward_started = True
        self.phase = 'drain'

    def prepare(self, admitted=True):
        assert self.phase == 'drain' and not self.frames and admitted
        # Snapshot only state/bindings that this update changes. External arrivals
        # after this point must not be erased by restoring an old queue snapshot.
        self.snapshot = (self.layout, self.state, tuple(self.bindings.items()))
        self.draft_registration = self.epoch + 1
        self.phase = 'prepared'

    def migrate(self):
        assert self.phase == 'prepared' and not self.frames
        before = self.retained()
        self.layout = 0 if self.backward_started else 1
        self.set_retained(*before)
        self.phase = 'migrated'
        assert self.retained() == before

    def patch(self, slot):
        assert self.phase in ('migrated', 'patching') and not self.frames
        assert slot in SLOTS and self.bindings[slot] == self.epoch
        self.bindings[slot] = self.epoch + 1
        self.phase = 'patching'

    def commit(self):
        assert self.phase == 'patching' and not self.frames
        assert set(self.bindings.values()) == {self.epoch + 1}
        self.epoch += 1
        self.snapshot = self.draft_registration = None
        self.phase = 'open'

    def abort(self):
        assert self.phase in ('prepared', 'migrated', 'patching') and not self.frames
        self.layout, self.state, bindings = self.snapshot
        self.bindings = dict(bindings)
        # Inverse of the candidate's registration, not cancellation of events
        # already accepted through the persistent old registration identities.
        self.snapshot = self.draft_registration = None
        self.failed = 'backward' if self.backward_started else 'forward'
        self.phase = 'open'

    def key(self):
        return (self.epoch, self.phase, self.layout, self.state,
                tuple(sorted(self.bindings.items())), tuple(sorted(self.frames.items())),
                tuple(sorted(self.waits.items())), self.output, tuple(sorted(self.arrived)),
                self.queue, tuple(sorted(self.delivered)), self.ready,
                self.parked_once, self.backward_started, self.failed,
                self.snapshot, self.draft_registration)

    def terminal(self):
        updated = self.epoch == 2 or bool(self.failed)
        return (updated and self.phase == 'open' and not self.frames and not self.waits
                and self.delivered == set(EVENTS))


def successors(model):
    actions = []
    for event in EVENTS:
        if event not in model.arrived:
            actions.append(('arrive:'+event, lambda m, event=event: m.arrive(event)))
    for task, (_, operation, progress) in sorted(model.frames.items()):
        if progress == 0 or (operation == 1 and progress == 1):
            # The first task must park between its two observable steps.
            if task == 'a' and progress == 1 and not model.parked_once:
                actions.append(('park:a', lambda m: m.park()))
            else:
                actions.append(('step:'+task, lambda m, task=task: m.step(task)))
        else:
            actions.append(('leave:'+task, lambda m, task=task: m.leave(task)))
    if model.phase == 'open':
        if model.queue:
            actions.append(('deliver:'+model.queue[0], lambda m: m.deliver()))
        if model.waits and model.ready:
            actions.append(('resume:a', lambda m: m.resume()))
        if model.epoch == 1 and not model.backward_started:
            actions.append(('close:backward', lambda m: m.close_back()))
    elif model.phase == 'drain' and not model.frames:
        actions.append(('prepare', lambda m: m.prepare()))
    elif model.phase == 'prepared':
        actions.append(('migrate', lambda m: m.migrate()))
    if model.phase in ('migrated', 'patching'):
        for slot in SLOTS:
            if model.bindings[slot] == model.epoch:
                actions.append(('patch:'+slot, lambda m, slot=slot: m.patch(slot)))
        if set(model.bindings.values()) == {model.epoch + 1}:
            actions.append(('commit', lambda m: m.commit()))
    if model.phase in ('prepared', 'migrated', 'patching'):
        actions.append(('abort:'+('backward' if model.backward_started else 'forward'), lambda m: m.abort()))
    for label, action in actions:
        following = deepcopy(model)
        action(following)
        following.check()
        yield label, following


def explore():
    """Explore all finite action interleavings in the explicit three-operation bound."""
    initial = EventModel(); initial.check()
    pending = [initial]; seen = set(); finished = []; transitions = 0
    while pending:
        model = pending.pop()
        if model.key() in seen:
            continue
        seen.add(model.key())
        if model.terminal():
            assert set(model.output) == EXPECTED_OUTPUT
            assert model.retained() == (722, 35)
            finished.append(model)
            continue
        following = list(successors(model))
        assert following, 'bounded nonterminal deadlock'
        transitions += len(following)
        pending.extend(m for _, m in following)
    return len(seen), transitions, finished
