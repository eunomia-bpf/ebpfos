"""Build and authenticate LLVM-derived cold object initialization recipes."""
import json
import pathlib
import shlex
import subprocess
import tempfile

import source_component
import target_component_providers


def compile_analyzer(output):
    source = pathlib.Path(__file__).with_name("ebpfos_cold_initializer.cpp")
    config = source_component.tool("llvm-config")
    compiler = source_component.tool("clang++-18")
    flags = shlex.split(subprocess.check_output(
        [str(config), "--cxxflags", "--ldflags"], text=True))
    command = [str(compiler), str(source), *flags, "-l:libLLVM.so.18.1", "-lstdc++", "-O2", "-o", str(output)]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        raise RuntimeError("LLVM cold initializer build failed: " + error.stderr.strip()) from error
    library = pathlib.Path(subprocess.check_output(
        [str(config), "--libdir"], text=True).strip()) / "libLLVM.so.18.1"
    return {"llvm_library_sha256": source_component.sha256_file(library.resolve()),
            "source_sha256": source_component.sha256_file(source),
            "compiler_sha256": source_component.sha256_file(compiler),
            "llvm_version": subprocess.check_output([str(config), "--version"], text=True).strip(),
            "analyzer_sha256": source_component.sha256_file(output)}


def extract(ir_path, specs):
    pairs = sorted({(s["constructor"], s["object_bytes"]) for s in specs if s.get("constructor")})
    with tempfile.TemporaryDirectory(prefix="ebpfos-cold-initializer-") as temporary:
        directory = pathlib.Path(temporary)
        executable = directory / "extract"
        identity = compile_analyzer(executable)
        reference = directory / "fill.ll"
        reference.write_text(target_component_providers.memory_provider("canonical_fill", "llvm.memset.p0.i64"))
        command = [str(executable), str(ir_path), str(reference)]
        for name, size in pairs:
            command.extend([name, str(size)])
        try:
            result = subprocess.run(command, check=True, capture_output=True, text=True) if pairs else None
        except subprocess.CalledProcessError as error:
            raise RuntimeError(error.stderr.strip()) from error
        recipes = json.loads(result.stdout) if pairs else []
        return {"contract": "llvm-cold-object-initializer-v1",
                "driver_sha256": source_component.sha256_file(pathlib.Path(__file__)),
                "source_ir_sha256": source_component.sha256_file(ir_path),
                "canonical_fill_ir_sha256": source_component.sha256_file(reference),
                "analyzer": identity, "recipes": recipes}


def apply(buffer, offset, address, recipe):
    """Package LLVM-certified object-relative writes into owned frozen storage."""
    size = recipe["object_bytes"]
    if address % recipe["object_alignment"] or offset < 0 or offset + size > len(buffer):
        raise RuntimeError("cold initializer object outside frozen storage")
    for write in recipe["writes"]:
        start, width = write["offset"], write["bytes"]
        if start < 0 or width < 0 or start + width > size:
            raise RuntimeError("cold initializer write outside certified object")
        if write["kind"] == "fill":
            raw = bytes([write["value"]]) * width
        elif write["kind"] == "constant":
            raw = int(write["hex"], 16).to_bytes(width, "little")
        elif write["kind"] == "self":
            if width != 8 or not 0 <= write["target_offset"] <= size:
                raise RuntimeError("cold initializer self pointer outside certified object")
            raw = (address + write["target_offset"]).to_bytes(width, "little")
        else:
            raise RuntimeError("unsupported cold initializer write")
        buffer[offset + start:offset + start + width] = raw
