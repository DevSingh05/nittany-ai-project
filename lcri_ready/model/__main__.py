"""`python -m lcri_ready.model [path]`: retrain on the synthetic set, save, print metrics JSON.

Lives here (not in train.py) so the saved model pickles as lcri_ready.model.train.Bundle.
"""
import json
import sys

from . import train_and_save
from .train import DEFAULT_PATH

print(json.dumps(train_and_save(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH), indent=2))
