# SPDX-License-Identifier: GPL-2.0-only
"""Build the C++ finite-symbol observer using the ordinary graph fixture."""
import argparse,json,subprocess,shutil
from tools import toolchain
from pathlib import Path

def main(argv=None):
    parser=argparse.ArgumentParser(__doc__);parser.add_argument('--out',required=True,type=Path);args=parser.parse_args(argv)
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);source=Path(__file__).resolve().parent
    shutil.copy2(toolchain.path('graph-fixture-source'),out/'graph_fixture_main.cpp')
    commands=[['cp',str(toolchain.path('graph-fixture.o')),str(out/'graph-fixture.o')],
              ['cp',str(toolchain.path('symbol-fixture')),str(out/'symbol-fixture')]]
    (out/'commands.json').write_text(json.dumps(commands,indent=2))
    for i,command in enumerate(commands):
        with(out/('build-'+str(i)+'.log')).open('w')as log:subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
    print(out/'symbol-fixture')
