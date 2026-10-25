"""Build the shared native-text completion audit for older retained toolkits."""
import gzip
import json
import shlex
import subprocess
from pathlib import Path


def toolkit_tool(tools, name, legacy):
    """Keep explicitly staged legacy variants; accept ordinary build names."""
    previous = Path(tools) / legacy
    return previous if previous.is_file() else Path(tools) / name


def native_text_tool(tools, work, out):
    tool = Path(tools) / 'constant-text-variants'
    if tool.is_file():
        return tool
    tool = Path(work) / 'constant-text-variants'
    flags = shlex.split(subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'irreader', 'object'], text=True))
    command = ['clang++-18', '-O1', *flags, '-std=c++17',
               str(Path(__file__).resolve().parents[2] /
                   'tools/componentizer/component_link/constant_text_variants.cpp'),
               '-o', str(tool)]
    built = subprocess.run(command, capture_output=True)
    (Path(out) / 'native-text-tool.log.gz').write_bytes(gzip.compress(
        json.dumps(dict(argv=command, rc=built.returncode)).encode() +
        b'\n' + built.stdout + built.stderr))
    if built.returncode:
        raise RuntimeError('native text-variant compiler build failed')
    return tool
