# Technical handoff | DAY 42 STRESS
Build Next.js/React + FastAPI institution-level banking stress studio. Use CSVs as source, methodology.md for formula contract, build_reference.py for deterministic reference. All amounts INR crore and rates decimal. Preserve source IDs and scenario order. No actual bank data. Do not call proxies regulatory metrics. Validate numeric, finite input; unique identifiers; PD/LGD within [0,1]; nonnegative principal, EAD >= principal; valid maturities and yields; reject missing required values and non-PSD correlation. Return undefined ratios on zero denominator. Do not replace negative unfunded cash with zero.

## Financial statements
Inputs: bank_balance_sheet.csv; bank_income_statement.csv. Outputs: Asset/liability/equity bridge; gross/net loans; annual income. Acceptance: Balance difference <=1e-7 crore.

## Capital
Inputs: capital_assumptions.csv; expected_capital_metrics.csv. Outputs: CET1, Tier1, CAR, RWA, leverage, gaps. Acceptance: Match reference ratios within 1e-8.

## Credit
Inputs: loan_portfolio.csv; credit_stress_parameters.csv. Outputs: PD/LGD clipping, EAD and allowance proxy. Acceptance: Match expected_credit_stress.csv; no invalid probabilities.

## Market
Inputs: securities_portfolio.csv; market_stress_parameters.csv. Outputs: Exact bond PV, duration and convexity; valuation change. Acceptance: Match expected_market_stress.csv; reject y<=-1.

## IRRBB
Inputs: repricing_schedule.csv. Outputs: Gap, NII and EVE sensitivity. Acceptance: Match expected_interest_rate_risk.csv.

## Liquidity
Inputs: liquidity_assumptions.csv. Outputs: 30-day curve, coverage proxy and shortage. Acceptance: Match expected_liquidity_stress.csv; no duplicate monetisation.

## Operational risk
Inputs: operational_risk_assumptions.csv. Outputs: Gross loss, recovery, expenses, disruption. Acceptance: No double count; use methodology coefficient.

## Integrated projection
Inputs: scenario_transmission_parameters.csv; macroeconomic_scenarios.csv. Outputs: 144 quarter results and balance sheets. Acceptance: Match both expected quarterly CSVs; flag unfunded cash.

## Reverse stress
Inputs: reverse_stress_assumptions.csv. Outputs: Loss, RWA, deposit capacity boundaries. Acceptance: Equality boundary, strict breach above; no-breach status.

## Monte Carlo
Inputs: monte_carlo_parameters.csv; correlation_matrix.csv. Outputs: 10,000 paths; percentiles; tails and breach frequency. Acceptance: PSD check; repeatable seed; no invented results.

## Management
Inputs: management_action_constraints.csv. Outputs: Minimum cost injection/funding, feasible status. Acceptance: Check constraints, report infeasible; no automatic actions.

## Validation and exports
Inputs: validation_cases.csv. Outputs: Expected vs actual; CSV export, assumptions version. Acceptance: Leave pending until application run; reject missing data.

## Visualisations
Capital trajectory, depletion waterfall, balance sheet composition, RWA composition, quarterly profit, credit heatmap, liquidity survival, deposit outflow, repricing ladder, scenario matrix, reverse frontier, Monte Carlo distribution, tail risk, sensitivity tornado, capital/liquidity resilience map. Expose assumptions, methodology, reference-vs-actual validation and downloadable reports. Use data_dictionary.xlsx for column names and types. Do not fabricate application test or simulation results.
