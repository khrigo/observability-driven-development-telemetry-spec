# Observability-Driven Development Telemetry Contract Specification

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25539410.svg)](https://doi.org/10.5281/zenodo.25539410)

An OpenTelemetry-aligned specification for declaring a service's telemetry — metrics, spans, log events and SLOs — *before* a feature is built, plus a pre-merge validator that enforces it in CI. This repository is the open-source companion artifact to *"Observability-Driven Development: Designing Telemetry Before Features in Service-Oriented Systems"* (DOI: [10.2139/ssrn.7807926](https://doi.org/10.2139/ssrn.7807926)).

> **Disclaimer:** The example service and identifiers are synthetic and vendor-neutral.

## What's inside

- **Telemetry contract schema (`schemas/telemetry-contract.schema.json`):** JSON Schema (draft 2020-12) for contracts written in YAML or JSON — OpenTelemetry-style naming, instruments, UCUM units, attribute cardinality and PII flags, spans, log events, SLOs with multi-window burn-rate alerting.
- **SLO / SLI contract template (`templates/slo-contract.template.yaml`):** availability and latency SLO skeletons.
- **Pre-merge validator (`tools/validate_telemetry_contract.py`):** rules T1–T8 (naming, unit consistency, unsafe metric attributes, dangling SLIs, latency buckets, critical-tier alerting, success metric), B1 breaking-change detection against the baseline contract, and S1 source-tree coverage.
- **Example service (`examples/checkout-service.telemetry.yaml`)** with matching instrumentation in `examples/src/`.
- **Workflow (`docs/methodology.md`):** how contracts move through design review, CI and post-release verification.

## Quick start

```bash
pip install -r requirements.txt
python tools/validate_telemetry_contract.py examples/checkout-service.telemetry.yaml \
  --baseline examples/checkout-service.telemetry.yaml --source-dir examples/src   # PASS
pytest -q
```

### CI usage

```yaml
- run: git show origin/main:telemetry.yaml > /tmp/base.yaml
- run: python tools/validate_telemetry_contract.py telemetry.yaml --baseline /tmp/base.yaml --source-dir src
```

## Repository structure

```text
.
├── CITATION.cff
├── LICENSE
├── README.md
├── docs/methodology.md
├── examples/{checkout-service.telemetry.yaml, src/}
├── schemas/telemetry-contract.schema.json
├── templates/slo-contract.template.yaml
├── tests/
└── tools/validate_telemetry_contract.py
```

## Citation

> Khrypchenko, I. (2026). Observability-Driven Development: Designing Telemetry Before Features in Service-Oriented Systems. *SSRN Electronic Journal*. https://doi.org/10.2139/ssrn.7807926

## License

MIT © Ihor Khrypchenko
