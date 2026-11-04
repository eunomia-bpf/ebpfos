"""Marshal a source context certificate for the C link-admission checker."""
import ctypes as C
import errno

KINDS = ('task', 'softirq', 'hardirq', 'nmi', 'boot')
RESOURCES = ('spin', 'mutex', 'rcu', 'reference', 'irq_save', 'spin_irq')
OPERATIONS = ('acquire', 'release', 'use', 'get_ref', 'save_irq', 'restore_irq',
              'disable_irq', 'enable_irq', 'sleep', 'call',
              'require_irqs_disabled', 'require_irqs_enabled')


class Resource(C.Structure):
    _fields_ = [('name', C.c_char_p), ('object', C.c_char_p), ('kind', C.c_int)]


class State(C.Structure):
    _fields_ = [('kind', C.c_int), ('sleepable', C.c_int), ('irq_disabled', C.c_int),
                ('held', C.POINTER(C.c_ubyte)), ('irq_stack', C.POINTER(C.c_size_t)),
                ('irq_depth', C.c_size_t)]


class Step(C.Structure):
    _fields_ = [('operation', C.c_int), ('resource', C.c_size_t),
                ('other', C.c_size_t), ('callee', C.c_size_t)]


class Block(C.Structure):
    _fields_ = [('before', State), ('steps', C.POINTER(Step)), ('step_count', C.c_size_t),
                ('successors', C.POINTER(C.c_size_t)), ('successor_count', C.c_size_t)]


class Function(C.Structure):
    _fields_ = [('name', C.c_char_p), ('before', State), ('after', State),
                ('blocks', C.POINTER(Block)), ('block_count', C.c_size_t),
                ('external', C.c_int), ('may_sleep', C.c_int)]


class Entry(C.Structure):
    _fields_ = [('function', C.c_size_t), ('before', State), ('after', State)]


class Program(C.Structure):
    _fields_ = [('resources', C.POINTER(Resource)), ('resource_count', C.c_size_t),
                ('functions', C.POINTER(Function)), ('function_count', C.c_size_t),
                ('entries', C.POINTER(Entry)), ('entry_count', C.c_size_t)]


class Error(C.Structure):
    _fields_ = [('function', C.c_char_p), ('reason', C.c_char_p),
                ('block', C.c_size_t), ('step', C.c_size_t)]


def _index(value):
    if not isinstance(value, int) or value < 0 or value > C.c_size_t(-1).value:
        raise ValueError('context index is outside its representation')
    return value


def certificate(data):
    """The owner supplies complete CFGs, source resource identities and imports.

    Opaque Native effects are trust assumptions. A local Native body can supply
    the same blocks as an eBPF body; the checker does not choose a code tier.
    """
    names = {row['name']: i for i, row in enumerate(data['resources'])}
    if len(names) != len(data['resources']):
        raise ValueError('duplicate context resource token')
    resources = (Resource * len(names))(*[
        Resource(row['name'].encode(), row['object'].encode(), RESOURCES.index(row['kind']))
        for row in data['resources']])

    def state(row):
        held = (C.c_ubyte * len(names))()
        for name, value in row.get('held', {}).items():
            if value not in (0, 1, 2):
                raise ValueError('invalid context resource state')
            held[names[name]] = value
        stack = (C.c_size_t * len(row.get('irq_stack', [])))(
            *[names[name] for name in row.get('irq_stack', [])])
        for key in ('sleepable', 'irq_disabled'):
            if row[key] not in (False, True):
                raise ValueError('context flags must be boolean')
        return State(KINDS.index(row['kind']), row['sleepable'], row['irq_disabled'],
                     held, stack, len(stack))

    functions = []
    for row in data['functions']:
        blocks = []
        for block in row.get('blocks', []):
            steps = []
            for op in block['steps']:
                operation = op['operation']
                token = names[op['resource']] if operation in OPERATIONS[:6] else 0
                parent = names[op['parent']] if operation == 'get_ref' else 0
                callee = _index(op['callee']) if operation == 'call' else 0
                steps.append(Step(OPERATIONS.index(operation), token, parent, callee))
            actions = (Step * len(steps))(*steps)
            edges = (C.c_size_t * len(block['successors']))(*map(_index, block['successors']))
            blocks.append(Block(state(block['before']), actions, len(actions), edges, len(edges)))
        graph = (Block * len(blocks))(*blocks)
        functions.append(Function(row['name'].encode(), state(row['before']), state(row['after']),
                                  graph, len(graph), bool(row.get('external', False)),
                                  bool(row.get('may_sleep', False))))
    functions = (Function * len(functions))(*functions)
    entries = (Entry * len(data['entries']))(*[
        Entry(_index(row['function']), state(row['before']), state(row['after'])) for row in data['entries']])
    return Program(resources, len(resources), functions, len(functions), entries, len(entries))


def admit(library, data):
    """Called after code loading; refusal changes no publication or code tier."""
    if data.get('stage') == 'source-facts':
        # The C++ source join derives certificates; this layer only marshals
        # them into the existing C checker after the actual program loads.
        # A partial source result cannot stand in for a complete certificate.
        functions = {row['id']: row for row in data['functions']}
        pending = [row['id'] for row in functions.values() if row['root_context_mask']]
        if not pending:
            raise OSError(errno.EPROTO, 'derived context graph has no source entry')
        reached = set()
        while pending:
            identity = pending.pop()
            if identity in reached:
                continue
            reached.add(identity)
            row = functions[identity]
            pending.extend(row['callees'])
            facts = row['resources']
            if not facts['complete'] or not row['contexts'] or not facts['certificates']:
                raise OSError(errno.EPROTO, row['id'] + ': unresolved source context obligations')
            for variant in facts['certificates']:
                admit(library, variant)
        return
    program, error = certificate(data), Error()
    check = library.rt_context_check
    check.argtypes = [C.POINTER(Program), C.POINTER(Error)]
    check.restype = C.c_int
    if check(C.byref(program), C.byref(error)):
        detail = ': '.join(x.decode() for x in (error.function, error.reason) if x)
        if error.function:
            detail += f' (block {error.block}, step {error.step})'
        raise OSError(C.get_errno() or errno.EPROTO, detail)
