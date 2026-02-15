# Logging and Alerting (basic)

This document describes simple approaches to capture failures and alert operators.

## Recommended options

- Forward system logs to a central syslog or log aggregation (rsyslog, fluentd, or similar).
- Use Prometheus + Alertmanager for metrics-based alerting; export metrics from containers or the host.
- For critical administrative failures or tool errors, configure the backend to log to stdout/stderr (captured by Docker logs) and forward important events to an external service (email, pager, or webhook).

## Minimal local alerting

- Install `node_exporter` on the host and configure simple alerts in Alertmanager (e.g., service down, repeated errors in logs).
- Consider sending critical logs to an external syslog for persistent archival and alert rules.
