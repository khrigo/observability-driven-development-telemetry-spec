"""Minimal OpenTelemetry instrumentation matching examples/checkout-service.telemetry.yaml."""
from opentelemetry import metrics  # type: ignore

meter = metrics.get_meter("checkout-service")
request_count = meter.create_counter("checkout.request.count", unit="{request}")
request_duration = meter.create_histogram("checkout.request.duration", unit="ms")
reorder_completed = meter.create_counter("checkout.reorder.completed", unit="{order}")
