"""Generate the full synthetic catalog and write JSONL artifacts.

Usage:
    python scripts/generate_all.py [--seed 42] [--config configs/experiment.yaml]
"""

from __future__ import annotations

import _bootstrap  # noqa: F401
import argparse

from kint_probe.generation import (
    generate_brands,
    generate_interactions,
    generate_products,
    generate_queries,
    generate_treatments,
    generate_users,
)
from kint_probe.ontology.validators import validate_catalog
from kint_probe.utils.io import PATHS, ensure_dir, read_yaml, write_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Kint-PROBE synthetic catalog.")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--config", default=str(PATHS.configs / "experiment.yaml"))
    parser.add_argument("--n-brands", type=int, default=20)
    parser.add_argument("--n-products", type=int, default=300)
    parser.add_argument("--n-users", type=int, default=100)
    parser.add_argument("--n-interactions", type=int, default=2000)
    parser.add_argument("--n-queries", type=int, default=200)
    args = parser.parse_args()

    cfg = read_yaml(args.config) if args.config else {}
    seed = args.seed if args.seed is not None else int(cfg.get("random_seed", 42))

    print(f"[generate] seed={seed}")
    brands = generate_brands(args.n_brands, seed=seed)
    products = generate_products(brands, args.n_products, seed=seed)
    users = generate_users(brands, args.n_users, seed=seed)
    interactions = generate_interactions(users, products, args.n_interactions, seed=seed)
    queries = generate_queries(products, users, args.n_queries, seed=seed)
    treatments = generate_treatments(seed=seed)

    report = validate_catalog(products, coherent=True)
    print(
        f"[validate] catalog ok={report.ok} "
        f"errors={len(report.errors)} warnings={len(report.warnings)}"
    )
    if report.errors:
        for e in report.errors[:10]:
            print(f"  ERROR: {e}")

    gd = ensure_dir(PATHS.generated)
    write_jsonl(gd / "brands.jsonl", brands)
    write_jsonl(gd / "products.jsonl", products)
    write_jsonl(gd / "users.jsonl", users)
    write_jsonl(gd / "interactions.jsonl", interactions)
    write_jsonl(gd / "queries.jsonl", queries)
    write_jsonl(gd / "treatments.jsonl", treatments)

    n_eligible = sum(1 for q in queries if q.eligible_product_ids)
    print(
        f"[write] {len(brands)} brands, {len(products)} products, {len(users)} users, "
        f"{len(interactions)} interactions, {len(queries)} queries "
        f"({n_eligible} with eligibility), {len(treatments)} treatments -> {gd}"
    )


if __name__ == "__main__":
    main()
