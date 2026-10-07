"""Finite reference-graph diagnostic; not a migration compiler or runtime.

Object identities and member selectors are specification notation. No handle
lookup, pointer tag, per-call accounting or kernel object discovery is supplied.
Quiescence, complete reference discovery and the layout correspondence are
assumptions, not facts established by this model.
"""
from copy import deepcopy
from dataclasses import dataclass, field


OBJECTS = ('a', 'b', 'cpu0', 'cpu1')
OFFSETS = ({'object': 0, 'value': 8, 'progress': 16, 'next': 24, 'self': 32},
           {'object': 0, 'value': 16, 'progress': 0, 'next': 32, 'self': 8})
TARGETS = {'global': ('a', 'object'), 'holder.alias': ('a', 'object'),
           'a.next': ('b', 'object'), 'b.next': ('a', 'object'),
           'a.self': ('a', 'object'), 'cpu[0]': ('cpu0', 'value'),
           'cpu[1]': ('cpu1', 'value'), 'wait.cursor': ('a', 'value'),
           'nullable': None}
ARRIVAL_TARGET = ('b', 'value')


def bases(epoch):
    # Fresh, disjoint ranges in this finite diagnostic, not an allocator proof.
    return {name: 0x1000 + epoch * 0x10000 + index * 0x1000
            for index, name in enumerate(OBJECTS)}


def address(target, locations, layout):
    if target is None:
        return 0
    object_id, member = target
    return locations[object_id] + OFFSETS[layout][member]


def initial_state():
    return {name: (17 + index, 31 + index) for index, name in enumerate(OBJECTS)}


@dataclass
class ReferenceModel:
    epoch: int = 0
    layout: int = 0
    phase: str = 'open'
    locations: dict = field(default_factory=lambda: bases(0))
    targets: dict = field(default_factory=lambda: dict(TARGETS))
    pointers: dict = field(default_factory=lambda: {
        slot: address(target, bases(0), 0) for slot, target in TARGETS.items()})
    values: dict = field(default_factory=initial_state)
    draft: object = None
    rebound: frozenset = frozenset()
    mutated: bool = False
    failed: str = ''
    delivered: bool = False

    def check_graph(self, pointers, locations, layout):
        assert set(pointers) == set(self.targets)
        assert set(locations) == set(OBJECTS)
        assert len(set(locations.values())) == len(OBJECTS)
        # Identity, target member, NULL and every alias are preserved separately.
        for slot, target in self.targets.items():
            assert pointers[slot] == address(target, locations, layout), slot
        assert pointers['global'] == pointers['holder.alias'] == pointers['a.self']
        assert pointers['a.next'] != pointers['b.next']
        assert pointers['cpu[0]'] != pointers['cpu[1]']

    def check(self):
        self.check_graph(self.pointers, self.locations, self.layout)
        expected = initial_state()
        if self.mutated:
            expected['a'] = (expected['a'][0] + 7, expected['a'][1])
            expected['b'] = (expected['b'][0], expected['b'][1] + 3)
        assert self.values == expected
        assert self.layout == (1 if self.epoch == 1 else 0)
        if self.phase == 'open':
            assert self.draft is None and not self.rebound
        else:
            assert self.phase == 'prepared' and self.draft is not None
            assert self.rebound <= self.targets.keys()
            assert self.draft['values'] == self.values
            for slot in self.targets:
                graph = self.draft if slot in self.rebound else {
                    'locations': self.locations, 'layout': self.layout}
                assert self.draft['pointers'][slot] == address(
                    self.targets[slot], graph['locations'], graph['layout'])
        if self.delivered:
            assert 'arrival' in self.targets

    def prepare(self, admitted=True, drained=True, inventory=None):
        assert self.phase == 'open' and not self.failed and self.epoch < 2
        assert admitted and drained
        # This equality states a supplied completeness obligation. Actual IR/BTF
        # discovery cannot yet establish it for live kernel objects/escaped refs.
        assert set(self.targets) == set(inventory if inventory is not None else self.targets)
        assert self.epoch == 0 or self.mutated
        layout = 1 if self.epoch == 0 else 0
        assert all(target is None or target[1] in OFFSETS[layout]
                   for target in self.targets.values())
        self.draft = {'layout': layout, 'locations': bases(self.epoch + 1),
                      'values': deepcopy(self.values), 'pointers': dict(self.pointers)}
        self.phase = 'prepared'

    def arrive(self):
        assert 'arrival' not in self.targets
        self.targets['arrival'] = ARRIVAL_TARGET
        self.pointers['arrival'] = address(ARRIVAL_TARGET, self.locations, self.layout)
        if self.draft is not None:
            # A new registered root joins the candidate rebind set. Abort must
            # retain the accepted old-layout root; commit must rebase it too.
            self.draft['pointers']['arrival'] = self.pointers['arrival']

    def rebase(self, slot):
        assert self.phase == 'prepared' and slot in self.targets and slot not in self.rebound
        self.draft['pointers'][slot] = address(
            self.targets[slot], self.draft['locations'], self.draft['layout'])
        self.rebound |= {slot}

    def commit(self):
        assert self.phase == 'prepared' and self.rebound == self.targets.keys()
        self.check_graph(self.draft['pointers'], self.draft['locations'], self.draft['layout'])
        self.layout = self.draft['layout']; self.locations = self.draft['locations']
        self.pointers = self.draft['pointers']; self.values = self.draft['values']
        self.epoch += 1
        self.draft = None; self.rebound = frozenset(); self.phase = 'open'

    def abort(self):
        assert self.phase == 'prepared'
        self.failed = 'forward' if self.epoch == 0 else 'backward'
        self.draft = None; self.rebound = frozenset(); self.phase = 'open'

    def mutate(self):
        assert self.phase == 'open' and self.epoch == 1 and not self.mutated
        value, progress = self.values['a']; self.values['a'] = (value + 7, progress)
        value, progress = self.values['b']; self.values['b'] = (value, progress + 3)
        self.mutated = True

    def deliver(self):
        assert self.phase == 'open' and 'arrival' in self.targets and not self.delivered
        assert self.pointers['arrival'] == address(ARRIVAL_TARGET, self.locations, self.layout)
        self.delivered = True

    def key(self):
        return repr((self.epoch, self.layout, self.phase, self.locations,
                     sorted(self.targets.items()), sorted(self.pointers.items()),
                     self.values, self.draft and (self.draft['layout'], self.draft['locations'],
                     self.draft['values'], sorted(self.draft['pointers'].items())),
                     sorted(self.rebound), self.mutated, self.failed, self.delivered))

    def terminal(self):
        return self.phase == 'open' and (self.epoch == 2 or bool(self.failed)) and self.delivered


def successors(model):
    actions = []
    if 'arrival' not in model.targets:
        actions.append(('arrive', lambda m: m.arrive()))
    if model.phase == 'open':
        if 'arrival' in model.targets and not model.delivered:
            actions.append(('deliver', lambda m: m.deliver()))
        if model.epoch == 1 and not model.mutated:
            actions.append(('mutate', lambda m: m.mutate()))
        if not model.failed and model.epoch < 2 and (model.epoch == 0 or model.mutated):
            actions.append(('prepare', lambda m: m.prepare()))
    else:
        for slot in sorted(model.targets.keys() - model.rebound):
            actions.append(('rebase:' + slot, lambda m, slot=slot: m.rebase(slot)))
        if model.rebound == model.targets.keys():
            actions.append(('commit', lambda m: m.commit()))
        actions.append(('abort', lambda m: m.abort()))
    for label, action in actions:
        following = deepcopy(model); action(following); following.check()
        yield label, following


def explore():
    initial = ReferenceModel(); initial.check()
    pending = [initial]; seen = set(); finished = []; edges = 0
    while pending:
        model = pending.pop()
        if model.key() in seen:
            continue
        seen.add(model.key())
        if model.terminal():
            finished.append(model); continue
        following = list(successors(model))
        assert following, 'bounded nonterminal deadlock'
        edges += len(following)
        pending.extend(m for _, m in following)
    return len(seen), edges, finished
