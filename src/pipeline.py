"""Run the whole pipeline: ingest -> transform -> report."""
import sys

from . import ingest, report, transform

if __name__ == "__main__":
    for step in (ingest, transform, report):
        if step.main() != 0:
            sys.exit(f"step {step.__name__} failed")
