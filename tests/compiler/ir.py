"""Small LLVM text helpers shared by compiler regression cases."""
import re


def nonempty_assembly(text):
    # An empty asm with a memory clobber preserves a source compiler barrier.
    return [body for body in re.findall(r'\basm(?: [a-z_]+)* "([^\"]*)"', text) if body]


def scalar_subspans(spans):
    """Every BPF scalar access fully contained in the supplied byte extents."""
    return {(at, width) for start, size in spans for width in (1, 2, 4, 8)
            for at in range(start, start + size - width + 1)}


def assert_same_ir(left, right):
    """Compare canonical LLVM IR, including metadata, across writer encodings."""
    import subprocess
    def printed(path):
        return subprocess.check_output(['llvm-dis-18', str(path), '-o', '-'], text=True).splitlines()[1:]
    assert subprocess.check_output(['llvm-dis-18', str(left), '-o', '-'], text=True).splitlines()[1:] == subprocess.check_output(['llvm-dis-18', str(right), '-o', '-'], text=True).splitlines()[1:], (left, right)
