"""Use the eval libraries' command-line module names in pytest too."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent / 'whole_image'))
