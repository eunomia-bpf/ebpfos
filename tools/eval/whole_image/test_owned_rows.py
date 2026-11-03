"""Real local-Git controls for the observed concurrent shared-row trap."""
from pathlib import Path
import difflib,fcntl,json,subprocess,tempfile,unittest
from unittest.mock import patch
from owned_rows import commit_selected,publish
