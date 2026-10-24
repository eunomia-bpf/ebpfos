#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build the C++ finite-symbol observer using the ordinary graph fixture."""
import argparse,json,subprocess
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(__doc__);parser.add_argument('--out',required=True,type=Path);args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);source=Path(__file__).resolve().parent
    text=(source/'test_pointer_graph_fixture.cpp').read_text()
    # Only main has implicit return zero. Renaming it without this explicit
    # return made the initial diagnostic fixture crash after successful output.
    end=text.rfind('}');assert end>=0
    helper=out/'graph_fixture_main.cpp';helper.write_text(text[:end]+'  return 0;\n'+text[end:])
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True).split()
    commands=[['clang++-18','-O1',*flags,'-std=c++17','-Dmain=graphFixtureMain','-c',str(helper),'-o',str(out/'graph-fixture.o')],['clang++-18','-O1',*flags,'-std=c++17',str(source/'test_symbol_result_fixture.cpp'),str(out/'graph-fixture.o'),'-o',str(out/'symbol-fixture')]]
    (out/'commands.json').write_text(json.dumps(commands,indent=2))
    for i,command in enumerate(commands):
        with(out/('build-'+str(i)+'.log')).open('w')as log:subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
    print(out/'symbol-fixture')
if __name__=='__main__':main()
