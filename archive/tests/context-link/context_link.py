"""Disconnected helper from e86f963212 parent; retained as history."""
import errno

def _admit_context(versions, contract):
    if contract is None:
        return
    if any(program['fd'] < 0 for version in versions for program in version.programs()):
        raise OSError(errno.EBADF, 'load programs before context admission')
    from runtime.link.context_contract import admit
    admit(versions[0].lib, contract)

