"""Bound aggregate host memory for concurrent whole-image LLVM readers."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import time


@contextmanager
def image_parse_slot(directory, slots=8):
    # Measured image linkers reach ~1.6 GiB each. Share eight readers between
    # batches, leaving room for compiler workers, report tables and KVM guests.
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    descriptor=None
    while descriptor is None:
        for index in range(slots):
            candidate=os.open(directory/str(index),os.O_CREAT|os.O_RDWR,0o600)
            try: fcntl.flock(candidate,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: os.close(candidate)
            else:
                descriptor=candidate
                break
        if descriptor is None: time.sleep(.1)
    try: yield
    finally: os.close(descriptor)
