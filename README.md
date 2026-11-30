# HCL Career Shaper – Project 5
# Discount and Promotion Impact Analysis

## Student details
- **Name:** Vivek Kumar
- **Roll Number:** 2500320101332
- **Project:** HCL Career Shaper – Project Topic 5
- **Domain:** Retail and E-commerce Analytics

## Project objective
Analyze how retail discounts and promotional campaigns relate to units sold, gross revenue, discount amount, net revenue and profit. Compare promotion-period sales with a matched non-promotion baseline, identify overlapping campaigns, and review zero-sales and unusual observations.

> **Dataset note:** The included dataset is synthetic and generated for academic demonstration. It is not actual HCL or retailer business data.

## What is included
| Folder / file | Purpose |
|---|---|
| `data/` | Three source CSV datasets for Python, Oracle and Power BI |
| `python/` | Data generation, validation, analysis and dashboard scripts |
| `outputs/` | Analysis summaries, quality report, charts and interactive dashboard |
| `sql/oracle_queries.sql` | Oracle table definitions and analytical SQL |
| `powerbi/measures.dax` | DAX measures and Date table formulas |
| `powerbi/PowerBI_Setup_Guide.md` | Import steps, relationships, pages and visual configuration |
| `powerbi/theme.json` | Optional Power BI report theme |
| `documentation/` | Project report and submission notes |
| `requirements.txt` | Python dependencies |

## Quick start (Python)
1. Extract the ZIP file.
2. Open the extracted `HCL_Project_5_Discount_Promotion_Impact` folder in VS Code or a terminal.
3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Run the analysis:

   ```bash
   python python/analyze_data.py
   ```

5. Open `outputs/interactive_sales_dashboard.html` in a browser.

The supplied CSV files are already included. To regenerate the synthetic source data first, run:

```bash
python python/generate_data.py
python python/analyze_data.py
```

Run commands from the project root folder.

## Dataset overview
- `data/sales_data.csv`: one row per date, store and product.
- `data/promotion_master.csv`: promotion name, dates and advertised discount.
- `data/sales_promotion_bridge.csv`: one row per sale-to-promotion association; supports overlapping campaigns.

The supplied dataset covers January–June 2025, eight products and three stores. The generator uses a fixed random seed so regenerated data is reproducible.

## Oracle SQL
1. Open Oracle SQL Developer and connect to your local database.
2. Open `sql/oracle_queries.sql` and run the table-creation section once.
3. Import the three CSV files into their matching tables using **Import Data**:
   - `promotion_master.csv` → `PROMOTION_MASTER`
   - `sales_data.csv` → `SALES_DATA`
   - `sales_promotion_bridge.csv` → `SALES_PROMOTION_BRIDGE`
4. Map CSV columns to the matching table columns. In `sales_data.csv`, map `Date` to `SALES_DATE`.
5. Import in the order shown above because the bridge table references the sales and promotion tables.
6. Run the validation queries at the bottom of `sql/oracle_queries.sql`.

Date fields should be imported as Oracle `DATE`; numeric fields as `NUMBER`. If the tables already exist, do not rerun the `CREATE TABLE` statements. Use the validation and analysis queries instead.

## Power BI
The project includes Power BI-ready CSV data, DAX measures, a theme and a step-by-step setup guide. Follow `powerbi/PowerBI_Setup_Guide.md`.

**Important:** A native `.pbix` report must be opened and saved in Microsoft Power BI Desktop. This ZIP supplies the complete data, model instructions, measures, theme, report design and matching interactive HTML dashboard; it does not pretend to contain a manually-authored `.pbix` file.

Recommended report pages:
1. Executive Overview
2. Promotion Analysis
3. Product & Category Analysis
4. Data Quality

## Important interpretation notes
- Campaign attribution is overlapping: a sale associated with two campaigns appears in both campaign totals. Campaign-attributed values must not be summed as unique company revenue.
- Revenue uplift is not the same as profit uplift. Review profit and margin alongside revenue.
- The matched baseline compares promotion-period rows with average non-promotion revenue for the same product, store and weekday. This is an observational comparison, not proof of causation.
- Outliers are flagged for investigation; records are not automatically deleted.
- Zero-sales rows are retained so zero-demand observations remain visible.

## Validation
Expected source row counts:
- Sales: **4,344**
- Promotions: **5**
- Sales-promotion bridge: **1,752**

After running the analysis, review `outputs/data_quality_report.csv`, `outputs/promotion_impact_summary.csv` and `outputs/outlier_review.csv`.

## Author
**Vivek Kumar**  
Roll Number: **2500320101332**

## Advanced analytics (grade-enhancement module)
Run the advanced analysis after installing requirements:

```bash
python python/advanced_analysis.py
```

This generates:
- `outputs/advanced_analytics_dashboard.html` – four-panel interactive dashboard
- `outputs/advanced_executive_kpis.csv` – executive KPI scorecard
- `outputs/discount_effectiveness.csv` – discount-band revenue, profit and margin
- `outputs/advanced_campaign_scorecard.csv` – campaign revenue, profit and unit uplift against matched baselines
- `outputs/welch_t_test_results.csv` – Welch independent-samples t-tests for revenue, units and profit
- `outputs/store_category_scorecard.csv` – store/category profitability segmentation
- `outputs/commercial_correlation_matrix.csv` – correlations among commercial variables
- `outputs/advanced_methodology_and_viva_notes.csv` – methodology and presentation notes

### How to discuss the advanced methods
1. **Matched baseline:** controls for product, store and weekday differences by comparing each exposed record with the average non-promotion record for the same combination.
2. **Welch t-test:** tests whether average promotion and non-promotion outcomes differ; it does not prove that promotions caused the difference.
3. **Discount bands:** reveals whether deeper discounts coincide with stronger sales but weaker margins.
4. **Profit uplift:** evaluates whether campaign-period profit per record exceeds the matched baseline, not just whether revenue rises.
5. **Correlation:** identifies associations and should not be described as causation.

### Important analytical limitations
The data is synthetic and observational. Promotions can overlap, so campaign-attributed totals are not additive. Campaign costs such as advertising spend and setup cost are not included; therefore **true campaign ROI is not calculable** from the supplied data. The analysis reports profit and matched-baseline profit uplift as useful proxies, not ROI. A stronger causal study would require randomized holdout stores/customers or a difference-in-differences design with a defensible control group.
