"""
Master pipeline runner — executes all phases in order.

Usage:
    set PYTHONPATH=src
    python run_pipeline.py              # full pipeline
    python run_pipeline.py --generate   # Phase 1 only
    python run_pipeline.py --skip-generate  # Phases 2-5 (data already exists)

Quick test (10% scale):
    set SCALE=0.1
    python run_pipeline.py
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
ENV = {**os.environ, "PYTHONPATH": SRC}


def run(script: str, label: str):
    print(f"\n{'='*60}\n  {label}\n{'='*60}")
    result = subprocess.run([sys.executable, script], env=ENV, cwd=ROOT)
    if result.returncode != 0:
        sys.exit(result.returncode)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true", help="Run Phase 1 only")
    parser.add_argument("--skip-generate", action="store_true", help="Skip Phase 1")
    args = parser.parse_args()

    if not args.skip_generate:
        run(os.path.join(SRC, "generators", "run_all.py"), "Phase 1: Generate synthetic data")
        if args.generate:
            return

    run(os.path.join(SRC, "cleaning", "clean_all.py"), "Phase 2a: Clean data")
    run(os.path.join(SRC, "features", "build_features.py"), "Phase 2b: Build features")
    run(os.path.join(SRC, "utils", "validation.py"), "Phase 2c: Validate data")

    print(f"\n{'='*60}\n  Phases 3-5 ready\n{'='*60}")
    print("  Phase 3:  jupyter notebook notebooks/01_eda.ipynb")
    print("  Phase 4:  python dashboard/app.py  ->  http://127.0.0.1:8050")
    print("  Phase 5:  see docs/ folder for KPI docs, case study, ER diagram")


if __name__ == "__main__":
    main()
