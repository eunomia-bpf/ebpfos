"""Census and evaluation command; calculation and orchestration live in libraries."""
import argparse
import importlib.util
from pathlib import Path
import sys

from .commands import BASELINES, CENSUS


def command(script, *, function_events=None):
    """Call the evaluation command for the selected library handler."""
    script = Path(script).resolve()
    entry = (script.parent if script.parent.name == 'eval' else script.parent.parent) / '__main__.py'
    name = script.stem.replace('_', '-')
    args = ['baseline', name] if script.parent.name == 'baselines' else [name]
    context = ['--function-events', str(function_events)] if function_events else []
    return [sys.executable, str(entry), *context, *args]


def _select(argv, registry, prog, description):
    parser = argparse.ArgumentParser(prog=prog, description=description)
    parser.add_argument('command', choices=sorted(registry))
    choice = parser.parse_args(argv[:1]).command
    return choice, argv[1:]


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ['--function-events']:
        from .function_table import journal_events
        parser = argparse.ArgumentParser(add_help=False)
        parser.add_argument('--function-events', type=Path)
        selected = parser.parse_args(args[:2])
        with journal_events(selected.function_events):
            return main(args[2:])
    name, args = _select(args, {**CENSUS, 'baseline': None, 'measure': None,
                               'verified-census': None, 'prepare-census': None, 'function-table': None},
                         'python3 -m tools.eval', __doc__)
    if name == 'prepare-census':
        from tools.eval.measure import prepare_census
        return prepare_census(args)
    if name == 'verified-census':
        from tools.eval.measure import verified_census
        return verified_census(args)
    if name == 'function-table':
        from tools.eval.function_table import main as function_table
        return function_table(args)
    if name == 'measure':
        from tools.eval.measure import main as measure
        return measure(args)
    if name == 'live':
        # The live transaction is a step of the measurement command, not a
        # second entry point: the rung commands reach it as `tools.eval live`.
        prior_path = sys.path[:]
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
            from tools.eval.live_transaction import main as transaction
            return transaction(args)
        finally:
            sys.path[:] = prior_path
    area, registry = 'whole_image', CENSUS
    display = name
    if name == 'baseline':
        name, args = _select(args, BASELINES, 'python3 -m tools.eval baseline',
                             'Native, livepatch and sched_ext baselines.')
        area, registry = 'baselines', BASELINES
        display = 'baseline ' + name
    module_name, use_exit = registry[name]
    path = Path(__file__).with_name(area) / (module_name + '.py')
    # Handlers run as __main__. Retention and the completed-run handoff
    # read that module's live configuration. Keep that same module identity and file
    # location while calling its library handler.
    prior_main, prior_argv, prior_path = sys.modules.get('__main__'), sys.argv, sys.path[:]
    spec = importlib.util.spec_from_file_location('__main__', path)
    module = importlib.util.module_from_spec(spec)
    try:
        sys.path.insert(0, str(path.parent))
        sys.path.insert(1, str(Path(__file__).with_name('whole_image')))
        sys.modules['__main__'] = module
        sys.argv = ['python3 -m tools.eval ' + display, *args]
        spec.loader.exec_module(module)
        result = module.main()
        return result if use_exit else None
    finally:
        if prior_main is None:
            sys.modules.pop('__main__', None)
        else:
            sys.modules['__main__'] = prior_main
        sys.argv, sys.path[:] = prior_argv, prior_path
