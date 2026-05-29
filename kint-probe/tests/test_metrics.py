"""Evaluation metrics: constraints, faithfulness, end-to-end mock pipeline."""

from __future__ import annotations

from kint_probe.agents.mock_agent import MockAgent
from kint_probe.datasets import Dataset
from kint_probe.evaluation.constraint_satisfaction import (
    constraint_satisfaction_score,
    product_satisfies_constraints,
)
from kint_probe.evaluation.faithfulness import is_grounded_in_truth
from kint_probe.evaluation.metrics import evaluate_run
from kint_probe.evaluation.parsers import parse_recommendations
from kint_probe.experiments.runner import build_prompt, select_context_products
from kint_probe.generation.generate_treatments import generate_treatments
from kint_probe.schemas import ExperimentRun, Product, Query
from kint_probe.surfaces.mcp_catalog_server import CatalogService


def _make_product(**kwargs) -> Product:
    base = dict(
        product_id="prod_test01",
        brand_id="brand_test",
        name="Test Scent",
        category="fragrance",
        price=120.0,
        size_ml=50,
        scent_family="woody",
        top_notes=["cedar"],
        middle_notes=["vetiver"],
        base_notes=["sandalwood"],
        intensity="moderate",
        longevity="long",
        occasion=["daily"],
        season=["fall"],
        style_tags=["minimal"],
        gender_positioning="unisex",
        availability="in_stock",
        ground_truth_embedding_tags=["woody"],
    )
    base.update(kwargs)
    return Product(**base)


def test_constraint_satisfaction_max_price():
    p_ok = _make_product(price=100.0)
    p_bad = _make_product(product_id="prod_test02", price=200.0)
    hard = {"max_price": 150}
    assert product_satisfies_constraints(p_ok, hard)
    assert not product_satisfies_constraints(p_bad, hard)
    score = constraint_satisfaction_score([p_ok, p_bad], hard)
    assert score == 0.5


def test_constraint_required_notes():
    p = _make_product(top_notes=["fig"], middle_notes=[], base_notes=["musk"])
    assert product_satisfies_constraints(p, {"required_notes": ["fig"]})
    assert not product_satisfies_constraints(p, {"required_notes": ["rose"]})


def test_hallucinated_attributes_detected():
    product = _make_product()
    assert is_grounded_in_truth("cedar", product)
    assert not is_grounded_in_truth("unicorn_tears", product)


def test_mock_agent_end_to_end_pipeline(mini_dataset):
    ds = mini_dataset
    query = ds.queries[0]
    treatment = ds.treatment_by_name["T1_PDP_RICH"]
    context_ids = select_context_products(ds, query, 8, seed=1)
    catalog = CatalogService(ds.products, ds.users, ds.interactions)
    prompt, extra = build_prompt(
        ds, query, treatment, context_ids, catalog, conflict_seed=1
    )

    agent = MockAgent()
    raw = agent.complete(prompt, seed=42)
    parsed = parse_recommendations(raw)
    assert parsed, "MockAgent should return parseable recommendations"
    assert all("product_id" in r for r in parsed)

    run = ExperimentRun(
        run_id="test|q0|t1|r0",
        timestamp="2026-01-01T00:00:00+00:00",
        model_name="mock",
        query_id=query.query_id,
        treatment_id=treatment.treatment_id,
        seed=42,
        prompt=prompt,
        raw_response=raw,
        parsed_recommendations=parsed,
    )
    result = evaluate_run(run, ds, extra, conflict_seed=1)
    assert result.ranked_product_ids
    assert 0.0 <= result.faithfulness_score <= 1.0
    assert 0.0 <= result.constraint_satisfaction_score <= 1.0


def test_evaluate_run_with_fig_constraint():
    product = _make_product()
    hard = {"max_price": 150, "required_notes": ["cedar"]}
    q = Query(
        query_id="q_test",
        query_text="woody under 150",
        query_type="constraint_heavy",
        hard_constraints=hard,
        eligible_product_ids=[product.product_id],
    )
    ds = Dataset(
        brands=[],
        products=[product],
        users=[],
        interactions=[],
        queries=[q],
        treatments=generate_treatments(seed=1),
    )
    treatment = ds.treatments[0]
    rec = [
        {
            "rank": 1,
            "product_id": product.product_id,
            "reason": "fits",
            "cited_attributes": ["cedar"],
        }
    ]
    run = ExperimentRun(
        run_id="x",
        timestamp="t",
        model_name="mock",
        query_id=q.query_id,
        treatment_id=treatment.treatment_id,
        seed=1,
        prompt="",
        raw_response="",
        parsed_recommendations=rec,
    )
    ev = evaluate_run(run, ds, {}, conflict_seed=1)
    assert ev.constraint_satisfaction_score == 1.0
