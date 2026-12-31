# JMeter Performance & Load Test Suite

![CI](https://github.com/Sanwal48/jmeter-performance-load-suite/actions/workflows/ci.yml/badge.svg)
![JMeter](https://img.shields.io/badge/Apache%20JMeter-5.6-D22128?logo=apachejmeter&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

A performance testing kit that combines an **Apache JMeter** HTTP load test plan with a **Python KPI gate**. JMeter generates the load and a results file (JTL); `check_results.py` then enforces pass/fail thresholds for error rate, average, p90, and p95 response times, so performance regressions fail the build automatically.

The target is the public [JSONPlaceholder](https://jsonplaceholder.typicode.com) API. The load profile is deliberately light (5 virtual users) to stay respectful of a free public demo service.

## What is covered

| Component | Purpose |
| --- | --- |
| Thread Group | 5 virtual users, 2 s ramp-up, 3 loops |
| HTTP Request Defaults + Header Manager | Shared host, HTTPS protocol, JSON headers |
| `GET /posts` and `GET /posts/${postId}` samplers | Read-heavy API traffic with a Counter-driven post id |
| Response Assertion | Every sample must return HTTP 200 |
| Duration Assertion | Every sample must complete within 3,000 ms |
| Simple Data Writer | Saves a CSV results file (`results/results.jtl`) |
| `check_results.py` | KPI threshold gate with Markdown summary and exit code |

## Default KPI thresholds

| KPI | Threshold |
| --- | --- |
| Error rate | <= 1% |
| Average response time | <= 1,500 ms |
| 90th percentile | <= 2,500 ms |
| 95th percentile | <= 3,000 ms |

Override any threshold with flags, for example `--max-p95-ms 2000`.

## Architecture

```
jmeter-performance-load-suite/
├── load-test-plan.jmx        # JMeter test plan
├── check_results.py          # KPI checker (standard library only)
├── sample-results.jtl        # sample JMeter CSV output for offline runs and unit tests
├── test_check_results.py     # Pytest unit tests for the KPI checker
└── .github/workflows/ci.yml  # runs JMeter headlessly, then the KPI gate
```

## Getting started

```bash
# 1. Run the load test (requires Apache JMeter 5.x and Java 8+)
mkdir -p results
jmeter -n -t load-test-plan.jmx -l results/results.jtl

# 2. Enforce KPI thresholds (exit code 1 = gate failed)
python check_results.py results/results.jtl --summary results/kpi-summary.md

# Try the checker without JMeter, using the bundled sample results
python check_results.py sample-results.jtl

# 3. Run the unit tests
pip install pytest
pytest -v
```

## CI

GitHub Actions downloads Apache JMeter, runs the plan in non-GUI mode, applies the KPI gate, and uploads the JTL results plus the Markdown KPI summary.

## Author

**Sanwal Farooq** — Lead SQA Engineer (Manual & Automation, AI-Powered QA)

- Portfolio: [sanwal48.github.io/qa-portfolio](https://sanwal48.github.io/qa-portfolio/)
- LinkedIn: [linkedin.com/in/sanwalfarooq](https://www.linkedin.com/in/sanwalfarooq/)
- GitHub: [github.com/Sanwal48](https://github.com/Sanwal48)

> Portfolio demo project built with public demo targets only. No company or client data is included.
