# Observability-Driven Development: Workflow

1. **Design review.** Before implementation, the feature owner writes or amends the service's telemetry contract: the metrics, spans and log events that will prove the feature works, plus the SLOs it must not degrade.
2. **Contract as code.** The contract lives next to the service (`telemetry.yaml`) and is versioned with semantic versioning. Removing or retyping a signal is a breaking change for dashboards and alerts and therefore a MAJOR bump.
3. **Pre-merge gate.** CI runs `tools/validate_telemetry_contract.py telemetry.yaml --baseline <main>/telemetry.yaml --source-dir src/`. The merge is blocked on schema errors, unsafe metric attributes (PII or high cardinality), dangling SLIs, missing alerting for critical services, undeclared breaking changes, or declared metrics not present in code.
4. **Dashboards and alerts from the contract.** SLOs and burn-rate alerts are generated from the contract, so the definition used in review is the one used in production.
5. **Post-release verification.** The feature's `success_metric` is checked against its hypothesis; signals that no one queries after two release cycles are candidates for removal in the next MAJOR version.

## Naming rules (OpenTelemetry-aligned)

- Dot-namespaced, lowercase, snake_case segments: `checkout.request.duration`.
- Units in UCUM style: `ms`, `s`, `By`, `1`, or annotations like `{request}`.
- Reuse semantic-convention attribute names where they exist (`http.route`, `http.response.status_code`).
- Identifiers such as user IDs, emails or order IDs belong on spans or logs (with redaction), never on metrics.
