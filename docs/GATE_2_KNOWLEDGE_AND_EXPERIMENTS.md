# Gate 2 — Knowledge Graph and Experiment Ledger

## Delivered
- Local SQLite graph for source, claim, interpretation, experiment, result and counter-evidence records.
- Explicit provenance string on every node.
- Typed relationships: supports, contradicts, interprets, tests, produces and derived_from.
- Foreign-key enforcement; dangling relationships are rejected.
- Experiment specification requires hypothesis, null hypothesis, baseline, control, metric, threshold and dataset provenance.
- Numeric evaluation reports a descriptive difference only; it does not claim causal effect.

## Important semantics
A source record is a citation candidate, not proof that a source is authentic or that it entails a claim. A graph edge records the researcher's asserted relationship and must itself be reviewed. Contradictory evidence must be retained rather than overwritten.

## Not delivered in this gate
No web crawler, DOI resolver, Sanskrit parser, automatic entailment model, vector database, graph visualization or multi-agent debate runtime. No network requests are performed by these modules.

## Test
Run `python -m pip install -e ".[dev]" && pytest -q`.
