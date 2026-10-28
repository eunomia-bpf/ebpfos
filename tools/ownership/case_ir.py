#!/usr/bin/env python3
"""Test typed field zero, address escape, operation table and lock scope."""
import os
import pathlib
import subprocess
import sys
import tempfile


def check(tool):
    plugin = pathlib.Path(tool).resolve()
    fixture = pathlib.Path(__file__).with_name("ir_fixture.c")
    with tempfile.TemporaryDirectory() as directory:
        env = dict(os.environ, E2_OWNERSHIP_DIR=directory)
        subprocess.run(["clang", "-O2", "-g", f"-fpass-plugin={plugin}", "-c",
                        str(fixture), "-o", str(pathlib.Path(directory) / "fixture.o")],
                       check=True, env=env)
        lines = next(pathlib.Path(directory).glob("*_ir_fixture.c.tsv")).read_text().splitlines()
        assert any("\taccess\t" in s and "\thead\tR\texact\t" in s for s in lines)
        assert any("\taccess\t" in s and "\ttail\tW\texact\t" in s for s in lines)
        assert any("\tescape\t" in s and "\ttail\tconsume\t" in s for s in lines)
        assert any("\thelper\t" in s and "\ttail\t" in s and "\tconsume\t" in s for s in lines)
        assert any("\ttable\t" in s and "\te2_fops\t0\te2_read" in s for s in lines)
        assert any("\ttable\t" in s and "\te2_proto_ops\t0\te2_read" in s for s in lines)
        assert any("\tmustlock\t" in s and "\te2_read\tpipe_inode_info\thead\tR\t" in s
                   and "mutex:" in s for s in lines)
        assert not any("\taccess\t" in s and "\te2_different_locks\t" in s
                       and "candidate:mutex" in s for s in lines)
        assert any("\taccess\t" in s and "\te2_forward\tpipe_inode_info\ttail\tW\texact\t" in s for s in lines)
    print("IR field, escape, table and lock candidate: OK")
    with tempfile.TemporaryDirectory() as directory:
        env = dict(os.environ, E2_OWNERSHIP_DIR=directory, E2_INSTRUMENT="1",
                   E2_INSTRUMENT_ALL="1")
        obj = pathlib.Path(directory) / "fixture.o"
        subprocess.run(["clang", "-O2", "-g", f"-fpass-plugin={plugin}", "-c",
                        str(fixture), "-o", str(obj)], check=True, env=env)
        symbols = subprocess.check_output(["llvm-nm", "-u", str(obj)], text=True)
        assert "__trace_bputs" in symbols, symbols
        sections = subprocess.check_output(["llvm-objdump", "-h", str(obj)], text=True)
        assert "__trace_printk_fmt" in sections, sections
    print("IR counting mode emits trace calls: OK")
    with tempfile.TemporaryDirectory() as directory:
        env = dict(os.environ, E2_OWNERSHIP_DIR=directory, E2_INSTRUMENT="1",
                   E2_INSTRUMENT_ALL="1", E2_SYNC_INSTRUMENT="1")
        obj = pathlib.Path(directory) / "fixture.o"
        subprocess.run(["clang", "-O2", "-g", f"-fpass-plugin={plugin}", "-c",
                        str(fixture), "-o", str(obj)], check=True, env=env)
        symbols = subprocess.check_output(["llvm-nm", "-u", str(obj)], text=True)
        assert "__trace_printk" in symbols, symbols
    print("IR synchronization mode emits field-address trace calls: OK")
