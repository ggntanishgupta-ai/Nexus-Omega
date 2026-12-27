from training.train_router import MODULES, fit_biases


def test_router_fit_returns_bounded_weights_and_diagnostics():
    examples = [
        {"target": "reasoning", "rejected": None, "reward": 1.0,
         "scores": {m: (0.95 if m == "reasoning" else 0.60) for m in MODULES}}
        for _ in range(12)
    ]
    weights, metrics = fit_biases(examples)
    assert set(weights) == set(MODULES)
    assert all(0.67 <= value <= 1.50 for value in weights.values())
    assert weights["reasoning"] > weights["memory"]
    assert metrics["pair_count"] > 0
    assert "Training-set diagnostic only" in metrics["warning"]
