'''One isolated plan. Only the validated API calls this module.'''
import json
import sys
from .data import calculate

if __name__ == "__main__":
    json.dump(calculate(json.load(sys.stdin)), sys.stdout, allow_nan=False)
