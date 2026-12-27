# NEXUS routing training

This is the first reproducible training stage for NEXUS Omega. It fits a small,
interpretable specialist-routing policy from explicit user ratings already stored
in the NEXUS SQLite database.

## What it trains
- Five specialist routing biases (reasoning, memory, world model, planning,
  metacognition), fitted with pairwise logistic preference learning.
- Positive feedback reinforces the selected specialist.
- Negative feedback treats the strongest unselected candidate as a weak
  counterfactual preference.
- Weights are bounded to approximately 0.67–1.49.

## What it does not train
It does not fine-tune, distil, or update any language-model/foundation-model
weights. It does not establish intelligence or consciousness. The training
accuracy is measured on the same feedback examples used for fitting and is
therefore not a generalisation score.

## Run
From the repository root, where the NEXUS database is available:

```bash
python training/train_router.py --db data/nexus.db
```

This is a dry run. Review the printed report, then apply only if the examples
are meaningful:

```bash
python training/train_router.py --db data/nexus.db --apply
```

At least 10 non-neutral feedback events spanning at least two specialist
modules are required. Do not fabricate ratings to satisfy this threshold.
Keep a backup of the SQLite database before applying a fit.

For a hosted instance, run this script in the same environment as its database;
do not commit the database or private user conversations to GitHub.
