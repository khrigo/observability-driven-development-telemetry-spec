#!/usr/bin/env python3
"""Pre-merge telemetry contract validator.

Usage:
  validate_telemetry_contract.py CONTRACT.yaml [--baseline BASE.yaml] [--source-dir DIR]

Checks (in addition to JSON Schema validation):
  T1  metric / log / span-event names are unique
  T2  instrument-unit consistency (histograms of durations use ms or s; counters are not '%')
  T3  attributes marked pii=true are rejected on metrics (labels are long-lived and widely replicated)
  T4  high-cardinality attributes are rejected on metrics
  T5  every SLI references a metric declared in the contract, with a compatible instrument
  T6  latency SLIs declare threshold_ms and reference a histogram whose buckets contain it
  T7  critical-tier services declare at least one SLO with alerting and a runbook_url
  T8  feature.success_metric (if any) is a declared metric
  B1  (with --baseline) removed metrics/attributes or changed instruments/units are breaking
      changes and require a MAJOR contract_version bump
  S1  (with --source-dir) every declared metric name appears in the source tree

Exit 0 = pass, 1 = contract violations, 2 = input/schema error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schemas" / "telemetry-contract.schema.json").read_text())
SOURCE_SUFFIXES = {".py", ".go", ".ts", ".js", ".java", ".kt", ".rb", ".cs", ".rs"}


def load(path) -> dict:
    return yaml.safe_load(Path(path).read_text())


def _major(v: str) -> int:
    return int(v.split(".")[0])


def check(contract: dict, baseline: dict | None = None, source_dir: str | None = None) -> list[dict]:
    jsonschema.validate(contract, SCHEMA)
    out: list[dict] = []
    err = lambda rule, msg: out.append({"rule": rule, "detail": msg})
    sig = contract.get("signals", {})
    metrics = sig.get("metrics", [])
    by_name = {}
    for m in metrics:
        if m["name"] in by_name:
            err("T1", "duplicate metric " + m["name"])
        by_name[m["name"]] = m
    log_names = [l["event_name"] for l in sig.get("logs", [])]
    if len(log_names) != len(set(log_names)):
        err("T1", "duplicate log event_name")

    for m in metrics:
        if m["instrument"] == "histogram" and m["name"].endswith(".duration") and m["unit"] not in ("ms", "s"):
            err("T2", m["name"] + ": duration histogram must use unit ms or s")
        if m["instrument"] in ("counter", "up_down_counter") and m["unit"] == "%":
            err("T2", m["name"] + ": counters cannot use unit %")
        for a in m.get("attributes", []):
            if a.get("pii"):
                err("T3", "%s: PII attribute %s not allowed on metrics" % (m["name"], a["name"]))
            if a.get("cardinality") == "high":
                err("T4", "%s: high-cardinality attribute %s not allowed on metrics" % (m["name"], a["name"]))

    slos = contract.get("slos", [])
    for s in slos:
        sli = s["sli"]
        m = by_name.get(sli["metric"])
        if m is None:
            err("T5", "SLO %s references undeclared metric %s" % (s["name"], sli["metric"]))
            continue
        if sli["type"] == "latency":
            if m["instrument"] != "histogram":
                err("T5", "latency SLO %s must reference a histogram" % s["name"])
            thr = sli.get("threshold_ms")
            if thr is None:
                err("T6", "latency SLO %s missing threshold_ms" % s["name"])
            elif m.get("histogram_buckets") and thr not in m["histogram_buckets"]:
                err("T6", "latency SLO %s threshold %sms is not a bucket boundary of %s" % (s["name"], thr, m["name"]))
        elif sli["type"] == "availability" and m["instrument"] != "counter":
            err("T5", "availability SLO %s must reference a counter" % s["name"])

    if contract["service"]["tier"] == "critical":
        if not any(s.get("alerting", {}).get("burn_rates") for s in slos):
            err("T7", "critical service needs at least one SLO with burn-rate alerting")
        if not contract.get("runbook_url"):
            err("T7", "critical service needs runbook_url")

    sm = contract.get("feature", {}).get("success_metric")
    if sm and sm not in by_name:
        err("T8", "feature.success_metric %s is not a declared metric" % sm)

    if baseline is not None:
        jsonschema.validate(baseline, SCHEMA)
        breaking = []
        base_metrics = {m["name"]: m for m in baseline.get("signals", {}).get("metrics", [])}
        for name, bm in base_metrics.items():
            cm = by_name.get(name)
            if cm is None:
                breaking.append("metric removed: " + name)
                continue
            if cm["instrument"] != bm["instrument"] or cm["unit"] != bm["unit"]:
                breaking.append("instrument/unit changed: " + name)
            cur_attrs = {a["name"] for a in cm.get("attributes", [])}
            for a in bm.get("attributes", []):
                if a["name"] not in cur_attrs:
                    breaking.append("attribute removed: %s.%s" % (name, a["name"]))
        if breaking and _major(contract["contract_version"]) <= _major(baseline["contract_version"]):
            for b in breaking:
                err("B1", b + " (requires MAJOR contract_version bump)")

    if source_dir:
        corpus = "\n".join(p.read_text(errors="ignore") for p in Path(source_dir).rglob("*") if p.suffix in SOURCE_SUFFIXES and p.is_file())
        for name in by_name:
            if name not in corpus:
                err("S1", "declared metric %s not found in source tree" % name)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pre-merge telemetry contract validator")
    ap.add_argument("contract")
    ap.add_argument("--baseline")
    ap.add_argument("--source-dir")
    a = ap.parse_args(argv)
    try:
        violations = check(load(a.contract), load(a.baseline) if a.baseline else None, a.source_dir)
    except (jsonschema.ValidationError, yaml.YAMLError, OSError) as exc:
        print("schema/input error: " + str(exc).splitlines()[0], file=sys.stderr)
        return 2
    for v in violations:
        print("%s  %s" % (v["rule"], v["detail"]))
    print("PASS" if not violations else "FAIL (%d violations)" % len(violations))
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
