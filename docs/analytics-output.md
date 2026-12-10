# Business Analytics Output

The reporting module reads successfully loaded and validated
troubleshooting batches from the dedicated PostgreSQL warehouse.

## Analytical Metrics

- Total troubleshooting records
- Receiver model distribution
- Support outcome distribution
- Aggregate troubleshooting step completion percentage

Step completion percentage is calculated as total completed
steps divided by total recorded steps, multiplied by 100.
It is not equivalent to the customer issue resolution rate.

## Execution

    python -m pipeline.analytics_report

## Output

- state/analytics/summary.json
- state/analytics/model_distribution.csv
- state/analytics/outcome_distribution.csv

The reporting transaction is read-only. Generated reports remain
outside source control and exclude individual subscriber identifiers.

## Scope

The implemented report covers S-01 troubleshooting records only.
Transaction revenue, dimensional analytics and other source
datasets are not included in the current reporting scope.
