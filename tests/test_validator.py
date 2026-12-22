import copy
import json
import sys
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from validate_telemetry_contract import check, main  # noqa: E402

EXAMPLE = ROOT / "examples" / "checkout-service.telemetry.yaml"
BASE = yaml.safe_load(EXAMPLE.read_text())


def rules(c, **kw):
    return {v["rule"] for v in check(c, **kw)}


def test_schema_is_valid():
    jsonschema.Draft202012Validator.check_schema(json.loads((ROOT / "schemas/telemetry-contract.schema.json").read_text()))


def test_example_passes_with_source_check():
    assert check(BASE, source_dir=str(ROOT / "examples" / "src")) == []


def test_template_is_valid_yaml_with_slos():
    t = yaml.safe_load((ROOT / "templates/slo-contract.template.yaml").read_text())
    assert len(t["slos"]) == 2


def test_bad_metric_name_rejected_by_schema():
    c = copy.deepcopy(BASE)
    c["signals"]["metrics"][0]["name"] = "CheckoutRequests"
    with pytest.raises(jsonschema.ValidationError):
        check(c)


def test_pii_and_high_cardinality_on_metric():
    c = copy.deepcopy(BASE)
    c["signals"]["metrics"][0]["attributes"].append({"name": "user.email", "type": "string", "pii": True, "cardinality": "high"})
    assert {"T3", "T4"} <= rules(c)


def test_dangling_sli():
    c = copy.deepcopy(BASE)
    c["slos"][0]["sli"]["metric"] = "checkout.missing.count"
    assert "T5" in rules(c)


def test_latency_threshold_must_be_bucket():
    c = copy.deepcopy(BASE)
    c["slos"][1]["sli"]["threshold_ms"] = 333
    assert "T6" in rules(c)


def test_critical_service_needs_alerting_and_runbook():
    c = copy.deepcopy(BASE)
    c.pop("runbook_url")
    for s in c["slos"]:
        s.pop("alerting", None)
    assert "T7" in rules(c)


def test_success_metric_declared():
    c = copy.deepcopy(BASE)
    c["feature"]["success_metric"] = "checkout.unknown.metric"
    assert "T8" in rules(c)


def test_breaking_change_requires_major_bump():
    c = copy.deepcopy(BASE)
    c["signals"]["metrics"][0]["attributes"].pop()
    c["contract_version"] = "1.3.0"
    assert "B1" in rules(c, baseline=BASE)
    c["contract_version"] = "2.0.0"
    assert "B1" not in rules(c, baseline=BASE)


def test_source_check_finds_missing_metric(tmp_path):
    (tmp_path / "app.py").write_text("meter.create_counter('checkout.request.count')\n")
    assert "S1" in rules(BASE, source_dir=str(tmp_path))


def test_cli(capsys):
    assert main([str(EXAMPLE), "--baseline", str(EXAMPLE)]) == 0
