"""Run a small, fast pilot using the `pilot:` overrides in experiment.yaml.

Usage:
    python scripts/run_pilot.py [--config configs/experiment.yaml]
"""

from __future__ import annotations

import _bootstrap  # noqa: F401
import argparse

from kint_probe.utils.env import load_env
from kint_probe.utils.io import PATHS, read_yaml
from run_experiment import run_experiment


def main() -> None:
    load_env()
    parser = argparse.ArgumentParser(description="Run a Kint-PROBE pilot.")
    parser.add_argument("--config", default=str(PATHS.configs / "experiment.yaml"))
    args = parser.parse_args()

    config = read_yaml(args.config)
    pilot = config.get("pilot", {})
    # Pilot overrides take precedence over the top-level config.
    merged = {**config, **pilot}
    merged.pop("pilot", None)
    print(f"[pilot] models={merged.get('models')} max_queries={merged.get('max_queries')}")
    run_experiment(merged)


if __name__ == "__main__":
    main()
