#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create the two editable digest config files.")
    parser.add_argument("--target", type=Path, required=True, help="Project root")
    parser.add_argument(
        "--preset",
        choices=("starter", "public-health"),
        default="starter",
        help="Configuration preset",
    )
    args = parser.parse_args()

    skill_root = Path(__file__).resolve().parent.parent
    source = skill_root / "assets" / ("starter" if args.preset == "starter" else "examples/public-health")
    target = args.target.resolve() / "digest-config"
    target.mkdir(parents=True, exist_ok=True)

    created: list[Path] = []
    existing: list[Path] = []
    for filename in ("research-directions.yaml", "journals.yaml"):
        destination = target / filename
        if destination.exists():
            existing.append(destination)
            continue
        shutil.copy2(source / filename, destination)
        created.append(destination)

    print(f"config_dir={target}")
    for path in created:
        print(f"created={path}")
    for path in existing:
        print(f"preserved_existing={path}")
    if existing:
        print("No existing configuration was overwritten.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
