# Mansfield RS + Signals + Dashboard (Pine Script v6)

A TradingView Pine Script v6 indicator that calculates **Mansfield Relative Strength (MRP)** against a configurable benchmark symbol, plots zero-line crossover triangle signals, and renders a live **Info Dashboard** table on the chart.

---

## Indicator Dashboard (Overview)

| Component / Metric | Details |
| :--- | :--- |
| **Pine Script Version** | `v6` (`overlay=false`) |
| **Default Benchmark** | `SP:SPX` (S&P 500) |
| **Default Resolution** | Weekly (`W`) — supports `D`, `W`, `M` |
| **Default SMA Length** | `52` bars |
| **Scale Multiplier** | `100` (Standard Mansfield) or `10` |
| **Zero-Line Signals** | Green up triangle (`ta.crossover(mrp, 0.0)`) & Red down triangle (`ta.crossunder(mrp, 0.0)`) |
| **On-Chart Table** | 2x6 dashboard at `position.top_right` (`Metric` / `Value`) |

### Live Table Rows Rendered on Chart

| Row | Metric Label | Displayed Value |
| :--- | :--- | :--- |
| **1** | `Benchmark` | `<sym> (<res>)` |
| **2** | `Mansfield RS` | Current `mrp` formatted to `#.##` (colored by Green/Red state) |
| **3** | `SMA(<smaLen>)` | Current `rpSma` formatted to `#.##` |
| **4** | `Trend State` | `GREEN (Outperform)` or `RED (Underperform)` |
| **5** | `Last Cross` | Latest signal (`Red -> Green`, `Green -> Red`, `Above 0`, `Below 0`) and bars since last cross (`ta.barssince`) |

---

## Calculation Formula

1. **Relative Price (`rp`)**:
   $$\text{RP} = \left(\frac{\text{close}}{\text{benchClose}}\right) \times 100.0$$
2. **Moving Average of RP (`rpSma`)**:
   $$\text{SMA}_{\text{RP}} = \text{SMA}(\text{RP}, \text{smaLen})$$
3. **Mansfield RS (`mrp`)**:
   $$\text{MRP} = \left(\left(\frac{\text{RP}}{\text{SMA}_{\text{RP}}}\right) - 1.0\right) \times \text{scale}$$
   where `scale` is `100.0` when **Multiply by 100 (Standard Mansfield)** is enabled, or `10.0` when disabled.

---

## Inputs

| Input Name | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `Benchmark Symbol` | `symbol` | `SP:SPX` | Benchmark ticker used to compute relative strength |
| `Resolution` | `timeframe` | `W` | Timeframe passed to `request.security` (`D`, `W`, `M`) |
| `SMA Length` | `int` | `52` | Lookback period (`minval=1`) for smoothing `rp` |
| `Multiply by 100 (Standard Mansfield)` | `bool` | `true` | Uses `100.0` scale factor if true, `10.0` if false |
| `Fill Gaps (barmerge.gaps_off)` | `bool` | `true` | Sets `gaps` mode in `request.security` |
| `Show Dashboard` | `bool` | `true` | Toggles rendering of the top-right dashboard table on the last bar |

---

## Installation in TradingView

1. Open **TradingView** and go to the **Pine Editor** tab at the bottom of the screen.
2. Copy the contents of `indicators/mansfield_rs_signals_dashboard.pine` into the editor.
3. Click **Save** and then **Add to Chart**.
4. Adjust benchmark, timeframe, SMA length, or dashboard visibility in the indicator **Settings**.

---

## License

This project is licensed under the **Mozilla Public License 2.0 (MPL-2.0)**. See the `LICENSE` file for details.
