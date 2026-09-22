#!/usr/bin/env python3
"""Nothing but the workload's own bytes may produce a workload PASS.

Five things have at various times stood in for a workload result: the
successor's PID observation, the publication verdict, the QEMU machine model's
"running" status, a timeout, and QEMU's exit code.  Each is evidence about
something other than the workload, and each is cheap to mistake for success
because it is available exactly when the real evidence is not.

These tests read the monitor's own source and pin the workload branch: the
verdict must be downstream of the exact UART comparison, must not be reachable
from an exception handler, and must not mention PID or publication state.
"""

import ast
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MONITOR = ROOT / "scripts/run-selfhost-successor-publication-monitor.py"
VERDICT = "EBPFOS_SELFHOST_SUCCESSOR_WORKLOAD_KVM_PASS"
UART_REFUSAL = "successor workload did not emit its exact UART oracle"


def workload_branch(source: str) -> tuple[int, int]:
    """Line bounds of the branch that may print the workload verdict."""
    lines = source.splitlines()
    verdict_line = next(index for index, text in enumerate(lines)
                        if VERDICT in text)
    start = next(index for index in range(verdict_line, -1, -1)
                 if lines[index].strip() == "if args.expect_successor_workload:")
    end = next(index for index in range(verdict_line, len(lines))
               if lines[index].strip() == "return 0")
    return start, end


def main() -> int:
    source = MONITOR.read_text(encoding="utf-8")
    lines = source.splitlines()
    start, end = workload_branch(source)
    branch = "\n".join(lines[start:end + 1])

    # Exactly one workload verdict, and the exact-UART refusal precedes it.
    # The refusal is located as a real fail() call rather than as text, so a
    # commented-out or stringified copy does not satisfy this.
    assert source.count(VERDICT) == 1, "the workload verdict must have one site"
    tree = ast.parse(source)
    refusal_lines = [
        node.lineno for node in ast.walk(tree)
        if isinstance(node, ast.Call) and
        isinstance(node.func, ast.Name) and node.func.id == "fail" and
        node.args and isinstance(node.args[0], ast.Constant) and
        isinstance(node.args[0].value, str) and
        node.args[0].value == UART_REFUSAL]
    assert refusal_lines, (
        "the exact-UART refusal is not a live fail() call")
    verdict_line = next(index for index, text in enumerate(lines, start=1)
                        if VERDICT in text)
    assert min(refusal_lines) < verdict_line, (
        "the exact UART comparison must precede the verdict it justifies")
    assert start < min(refusal_lines) <= end + 1, (
        "the exact-UART refusal must live in the workload branch")

    # A timeout or a broken connection must not reach the verdict. The verdict
    # may not sit inside any except handler.
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        handler = ast.get_source_segment(source, node) or ""
        assert VERDICT not in handler, (
            "the workload verdict is reachable from an exception handler")

    # The PID observation is publication evidence; it must not appear in the
    # branch that decides a workload result.
    for name in ("donor_pid", "donor_tgid"):
        assert name not in branch, (
            f"{name} is publication evidence and must not reach the workload "
            "verdict")

    # The machine model's status may only produce a refusal, never a pass:
    # every query-status in the branch is followed by a fail() before the
    # verdict is printed.
    for match in re.finditer(r'query-status', branch):
        tail = branch[match.end():]
        next_fail = tail.find("fail(")
        next_verdict = tail.find(VERDICT)
        assert next_fail != -1 and (next_verdict == -1 or
                                    next_fail < next_verdict), (
            "a query-status observation reaches the verdict without a refusal")

    # The monitor never reads QEMU's exit code, so it cannot be mistaken for a
    # workload result.
    assert "qemu.exit" not in source and "returncode" not in source, (
        "the monitor must not consult QEMU's exit status")

    # The publication verdict is a separate print and may not be emitted by
    # the workload branch.
    assert "EBPFOS_SELFHOST_SUCCESSOR_PUBLICATION_KVM_PASS" not in branch, (
        "the publication verdict must not be printed by the workload branch")

    print("SELFHOST_SUCCESSOR_NO_WORKLOAD_SUCCESS_CONVERSION_PASS "
          f"branch_lines={end - start + 1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
