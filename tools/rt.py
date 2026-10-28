#!/usr/bin/env python3
"""Component loading and shared native build tools."""
import importlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

COMMANDS = {
    'components': ('runtime.link.components', 'main'),
    'native-build': ('runtime.native.native_build', 'main'),
    'native-image-versions': ('runtime.native.native_image_versions', 'main'),
    'native-image-contracts': ('runtime.native.native_image_versions', 'complete'),
    'imports': ('runtime.link.imports', 'main'),
    'plan-native-imports': ('runtime.native.native_imports', 'main'),
    'link-units': ('runtime.link.link_units', 'main'),
    'compatibility': ('runtime.link.compatibility', 'main'),
}

def main(arguments=None):
    arguments = list(sys.argv[1:] if arguments is None else arguments)
    if not arguments or arguments[0] in ('-h', '--help'):
        print('usage: python3 tools/rt.py <'+ '|'.join(COMMANDS) +'> --help')
        return
    command, *rest = arguments
    if command not in COMMANDS:
        raise SystemExit('unknown runtime command: '+command)
    module, function = COMMANDS[command]
    handler = getattr(importlib.import_module(module), function)
    sys.argv = [sys.argv[0], *rest]
    return handler(rest) if command in ('components', 'native-image-contracts') else handler()

if __name__ == '__main__':
    main()
