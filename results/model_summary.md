# Model results (written by 03_model.ipynb)

Trained on 1412 days from 2022-2025, tested on 352 days in 2026. Error is the average gap between predicted and actual % change vs. normal, in percentage points (lower is better).

| Mode | Model | All days | Rainy/snowy days | Storm days |
|---|---|---|---|---|
| Subway | No change | 6.8 | 17.2 | 31.6 |
| Subway | Linear regression | 5.5 | 8.2 | 9.8 |
| Subway | Random forest | 5.4 | 10.7 | 20.2 |
| Subway | Gradient boosting | 5.1 | 9.9 | 16.9 |
| Bus | No change | 6.9 | 19.6 | 38.3 |
| Bus | Linear regression | 5.1 | 7.1 | 2.4 |
| Bus | Random forest | 5.2 | 10.4 | 19.7 |
| Bus | Gradient boosting | 5.1 | 10.4 | 12.4 |
| LIRR + Metro-North | No change | 8.5 | 20.6 | 38.3 |
| LIRR + Metro-North | Linear regression | 7.3 | 12.9 | 7.7 |
| LIRR + Metro-North | Random forest | 7.0 | 14.1 | 23.8 |
| LIRR + Metro-North | Gradient boosting | 6.7 | 14.0 | 19.8 |
| MTA bridges & tunnels | No change | 4.4 | 14.4 | 32.0 |
| MTA bridges & tunnels | Linear regression | 3.6 | 9.2 | 10.1 |
| MTA bridges & tunnels | Random forest | 3.6 | 9.5 | 18.1 |
| MTA bridges & tunnels | Gradient boosting | 3.4 | 8.1 | 11.0 |

Best model for each mode on rainy/snowy days: MTA bridges & tunnels: Gradient boosting, Bus: Linear regression, LIRR + Metro-North: Linear regression, Subway: Linear regression

## Most important inputs (subway, gradient boosting)

- Holiday: 1.67 points
- Month: 1.30 points
- Snow today: 0.43 points
- Rain today (Central Park): 0.21 points
- Day of the week: 0.21 points

## 2026 storm days, subway

| Storm | Actual | Linear | Random forest | Gradient boosting |
|---|---|---|---|---|
| Jan 25, 2026 (Sun), 11" snow | -58% | -48% | -24% | -37% |
| Feb 23, 2026 (Mon), 11" snow | -78% | -48% | -18% | -26% |
| Aug 3, 2026 (Mon), 2.8" rain | -8% | -9% | -6% | -7% |
| Aug 20, 2026 (Thu), 2.9" rain | -9% | -10% | -10% | -8% |
| Nov 12, 2026 (Thu), 3.6" rain | -5% | -12% | -8% | -15% |
