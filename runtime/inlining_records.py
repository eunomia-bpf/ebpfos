"""Retain LLVM inlining decisions at each native compilation stage."""
from pathlib import Path


def clang_command(command, record):
    record = Path(record).resolve()
    record.parent.mkdir(parents=True, exist_ok=True)
    return [*command, '-fsave-optimization-record',
            '-foptimization-record-file='+str(record),
            '-foptimization-record-passes=(inline|always-inline)']


def opt_command(command, record):
    record = Path(record).resolve()
    record.parent.mkdir(parents=True, exist_ok=True)
    return [*command, '-pass-remarks-output='+str(record),
            '-pass-remarks-filter=(inline|always-inline)']
