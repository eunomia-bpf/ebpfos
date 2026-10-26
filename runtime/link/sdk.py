"""Headers shared by runtime builders using a frozen Linux SDK."""
import sys


def sdk_includes(sdk,work,run):
    """Share the frozen SDK setup across managers and removable observers."""
    includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    # A frozen kernel source archive does not contain generated libbpf headers.
    # Build against its own UAPI without writing into a shared SDK checkout.
    if not (sdk/'tools/lib/bpf/bpf_helper_defs.h').is_file():
        generated=work/'sdk-headers';generated.mkdir(exist_ok=True)
        (generated/'bpf_helper_defs.h').write_bytes(run('bpf-helper-definitions',[
            sys.executable,sdk/'scripts/bpf_doc.py','--header',
            '--filename',sdk/'include/uapi/linux/bpf.h']))
        includes.insert(0,'-I'+str(generated))
    return includes
