#!/usr/bin/env python3
"""Fit NEXUS's specialist router from explicit human feedback.

This trains only the small module-selection policy, never a language model.
By default it is a dry run; pass --apply to write fitted weights to SQLite.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import sqlite3
from pathlib import Path

MODULES = ("reasoning", "memory", "world_model", "planning", "metacognition")


def load_examples(db_path: Path, project_id: str):
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    rows = db.execute(
        """SELECT f.reward, f.module AS rated_module, c.modules_json
           FROM agent_feedback f JOIN agent_cycles c ON c.id=f.cycle_id
           WHERE f.project_id=? ORDER BY f.created_at""", (project_id,)
    ).fetchall()
    db.close()
    examples = []
    for row in rows:
        reward = float(row["reward"])
        if reward == 0:
            continue
        try:
            candidates = json.loads(row["modules_json"])
        except (TypeError, json.JSONDecodeError):
            continue
        scores = {x.get("module"): float(x.get("base_score", x.get("score", 0)))
                  for x in candidates if x.get("module") in MODULES}
        rated = row["rated_module"]
        if rated not in scores or len(scores) < 2:
            continue
        # Positive feedback reinforces the selected module. Negative feedback
        # weakly prefers the strongest unselected candidate as a counterfactual.
        target = rated if reward > 0 else max(
            (m for m in scores if m != rated), key=lambda m: scores[m]
        )
        examples.append({"target": target, "rejected": rated if reward < 0 else None,
                         "reward": reward, "scores": scores})
    return examples


def fit_biases(examples, epochs=400, learning_rate=0.04, l2=0.02):
    bias = {m: 0.0 for m in MODULES}
    pairs = []
    for ex in examples:
        target = ex["target"]
        for other in MODULES:
            if other != target and other in ex["scores"]:
                # Candidate score is a fixed input feature; learned bias is
                # the trainable parameter for each specialist.
                diff = (ex["scores"][target] + bias[target]) - (
                    ex["scores"][other] + bias[other])
                pairs.append((target, other, diff))
    if not pairs:
        raise ValueError("No usable pairwise preference examples.")
    for _ in range(epochs):
        grad = {m: -l2 * bias[m] for m in MODULES}
        for target, other, diff in pairs:
            # Stable sigmoid for pairwise logistic loss.
            p_wrong = 1.0 / (1.0 + math.exp(max(-30.0, min(30.0, diff))))
            grad[target] += p_wrong
            grad[other] -= p_wrong
        scale = learning_rate / len(pairs)
        for m in MODULES:
            bias[m] += scale * grad[m]
            bias[m] = max(-0.4, min(0.4, bias[m]))
    weights = {m: round(math.exp(bias[m]), 5) for m in MODULES}
    correct = sum(1 for target, other, feature_diff in pairs
                  if (feature_diff + bias[target] - bias[other]) >= 0.0)
    return weights, {"pairwise_training_accuracy": round(correct / len(pairs), 4),
                     "pair_count": len(pairs), "epochs": epochs,
                     "warning": "Training-set diagnostic only; not held-out accuracy."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=os.getenv("NEXUS_DB", "data/nexus.db"))
    parser.add_argument("--project", default="default")
    parser.add_argument("--apply", action="store_true",
                        help="write fitted routing weights to SQLite; otherwise dry-run")
    args = parser.parse_args()
    db_path = Path(args.db)
    if not db_path.exists():
        raise SystemExit(f"Database not found: {db_path}")
    examples = load_examples(db_path, args.project)
    modules_seen = {ex["target"] for ex in examples}
    if len(examples) < 10 or len(modules_seen) < 2:
        raise SystemExit(
            f"Need at least 10 non-neutral feedback examples spanning 2+ modules; "
            f"found {len(examples)} examples across {len(modules_seen)} target modules. "
            "Collect more genuine feedback before fitting."
        )
    weights, metrics = fit_biases(examples)
    report = {"project_id": args.project, "training_examples": len(examples),
              "modules_with_target_labels": sorted(modules_seen),
              "fitted_routing_weights": weights, "metrics": metrics,
              "applied": bool(args.apply),
              "scope": "specialist router only; no LLM/foundation-model weights changed"}
    if args.apply:
        db = sqlite3.connect(db_path)
        for module, weight in weights.items():
            db.execute(
                """INSERT INTO agent_module_weights(project_id,module,weight,observations,updated_at)
                   VALUES(?,?,?,?,datetime('now'))
                   ON CONFLICT(project_id,module) DO UPDATE SET
                   weight=excluded.weight, observations=excluded.observations,
                   updated_at=excluded.updated_at""",
                (args.project, module, weight, len(examples))
            )
        db.commit()
        db.close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
