"""
HCL Career Shaper Project 5
Discount and Promotion Impact Analysis
Run from the project root: python python/analyze_data.py
"""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

try:
    import plotly.express as px
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
except ImportError as exc:
    raise SystemExit("Plotly is required. Install dependencies with: python -m pip install -r requirements.txt") from exc

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

sales = pd.read_csv(DATA / "sales_data.csv", parse_dates=["Date"])
promos = pd.read_csv(DATA / "promotion_master.csv", parse_dates=["Start_Date", "End_Date"])
bridge = pd.read_csv(DATA / "sales_promotion_bridge.csv")

# Core data quality checks
quality = pd.DataFrame([
    ("sales_rows", len(sales)),
    ("duplicate_sales_keys", int(sales["Sales_Key"].duplicated().sum())),
    ("missing_cells", int(sales.isna().sum().sum())),
    ("negative_units", int((sales["Units_Sold"] < 0).sum())),
    ("negative_net_revenue", int((sales["Net_Revenue"] < 0).sum())),
    ("zero_sales_rows", int((sales["Units_Sold"] == 0).sum())),
    ("injected_outlier_rows", int((sales["Injected_Outlier"] == 1).sum())),
    ("promotion_rows", int((sales["Promotion_Flag"] == 1).sum())),
    ("non_promotion_rows", int((sales["Promotion_Flag"] == 0).sum())),
    ("promotion_master_rows", len(promos)),
    ("sales_promotion_bridge_rows", len(bridge)),
], columns=["metric", "value"])
quality.to_csv(OUT / "data_quality_report.csv", index=False)

# Product performance
product = (sales.groupby(["Product_ID", "Product_Name", "Category"], as_index=False)
           .agg(Units_Sold=("Units_Sold", "sum"),
                Net_Revenue=("Net_Revenue", "sum"),
                Discount_Amount=("Discount_Amount", "sum"),
                Profit=("Profit", "sum")))
product.sort_values("Net_Revenue", ascending=False).to_csv(OUT / "product_performance.csv", index=False)

# Daily sales summary
daily = (sales.assign(Sales_Type=np.where(sales["Promotion_Flag"].eq(1), "Promotion", "No Promotion"))
         .groupby(["Date", "Sales_Type"], as_index=False)
         .agg(Net_Revenue=("Net_Revenue", "sum"), Units_Sold=("Units_Sold", "sum"), Profit=("Profit", "sum")))
daily.to_csv(OUT / "daily_sales_summary.csv", index=False)

# Matched baseline: same product, store and weekday, using non-promotion observations.
sales["Weekday"] = sales["Date"].dt.day_name()
baseline = (sales[sales["Promotion_Flag"] == 0]
            .groupby(["Product_ID", "Store", "Weekday"], as_index=False)
            .agg(Baseline_Avg_Revenue=("Net_Revenue", "mean"),
                 Baseline_Avg_Profit=("Profit", "mean")))
promo_rows = sales[sales["Promotion_Flag"] == 1].merge(
    bridge, on="Sales_Key", how="inner"
).merge(baseline, on=["Product_ID", "Store", "Weekday"], how="left")

campaign = (promo_rows.groupby("Promotion_ID", as_index=False)
            .agg(Promo_Name=("Promo_Names", lambda s: s.mode().iloc[0] if not s.mode().empty else ""),
                 Exposed_Sales_Rows=("Sales_Key", "nunique"),
                 Promo_Net_Revenue=("Net_Revenue", "sum"),
                 Promo_Profit=("Profit", "sum"),
                 Promo_Discount=("Discount_Amount", "sum"),
                 Promo_Avg_Revenue=("Net_Revenue", "mean"),
                 Matched_Baseline_Avg_Revenue=("Baseline_Avg_Revenue", "mean")))
campaign["Revenue_Uplift_Pct"] = np.where(
    campaign["Matched_Baseline_Avg_Revenue"].ne(0),
    (campaign["Promo_Avg_Revenue"] - campaign["Matched_Baseline_Avg_Revenue"])
    / campaign["Matched_Baseline_Avg_Revenue"] * 100,
    np.nan
)
campaign.to_csv(OUT / "promotion_impact_summary.csv", index=False)

# Outlier review: preserve rows; flag by IQR and keep the known injected flag.
q1, q3 = sales["Net_Revenue"].quantile([0.25, 0.75])
iqr = q3 - q1
sales["IQR_Outlier_Flag"] = ((sales["Net_Revenue"] < q1 - 1.5 * iqr) |
                              (sales["Net_Revenue"] > q3 + 1.5 * iqr)).astype(int)
outliers = sales[(sales["IQR_Outlier_Flag"] == 1) | (sales["Injected_Outlier"] == 1)].copy()
outliers.to_csv(OUT / "outlier_review.csv", index=False)

# Static charts
monthly = (sales.set_index("Date").resample("MS")
           .agg(Net_Revenue=("Net_Revenue", "sum"), Profit=("Profit", "sum")).reset_index())
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(monthly["Date"], monthly["Net_Revenue"], marker="o", label="Net Revenue")
ax.set_title("Monthly Net Revenue")
ax.set_xlabel("Month")
ax.set_ylabel("Net Revenue")
ax.grid(True, alpha=0.25)
fig.tight_layout()
fig.savefig(OUT / "monthly_revenue_trend.png", dpi=170)
plt.close(fig)

fig, ax = plt.subplots(figsize=(10, 5))
plot_campaign = campaign.sort_values("Revenue_Uplift_Pct", ascending=True)
ax.barh(plot_campaign["Promotion_ID"], plot_campaign["Revenue_Uplift_Pct"])
ax.set_title("Matched-Baseline Revenue Uplift by Campaign")
ax.set_xlabel("Revenue uplift (%)")
ax.set_ylabel("Promotion ID")
ax.axvline(0, linewidth=1)
fig.tight_layout()
fig.savefig(OUT / "promotion_uplift.png", dpi=170)
plt.close(fig)

# Interactive Plotly dashboard with four coordinated analysis views.
monthly["Month"] = monthly["Date"].dt.strftime("%b %Y")
category = sales.groupby("Category", as_index=False).agg(Net_Revenue=("Net_Revenue", "sum"), Profit=("Profit", "sum"))
promo_compare = sales.groupby("Promotion_Flag", as_index=False).agg(
    Net_Revenue=("Net_Revenue", "sum"), Profit=("Profit", "sum"), Units_Sold=("Units_Sold", "sum"))
promo_compare["Sales Type"] = promo_compare["Promotion_Flag"].map({0: "No Promotion", 1: "Promotion"})
store = sales.groupby("Store", as_index=False).agg(Net_Revenue=("Net_Revenue", "sum"), Profit=("Profit", "sum"))

fig = make_subplots(
    rows=2, cols=2,
    subplot_titles=("Monthly Net Revenue", "Revenue by Category",
                    "Promotion vs Non-Promotion", "Revenue by Store"),
    specs=[[{"type": "xy"}, {"type": "domain"}], [{"type": "xy"}, {"type": "xy"}]]
)
fig.add_trace(go.Scatter(x=monthly["Month"], y=monthly["Net_Revenue"], mode="lines+markers",
                         name="Net Revenue"), row=1, col=1)
fig.add_trace(go.Pie(labels=category["Category"], values=category["Net_Revenue"], name="Category"),
              row=1, col=2)
fig.add_trace(go.Bar(x=promo_compare["Sales Type"], y=promo_compare["Net_Revenue"],
                     name="Net Revenue by Promotion Flag"), row=2, col=1)
fig.add_trace(go.Bar(x=store["Store"], y=store["Net_Revenue"], name="Net Revenue by Store"),
              row=2, col=2)
fig.update_layout(
    title="HCL Project 5 | Discount and Promotion Impact Analysis",
    height=850, template="plotly_white", barmode="group",
    annotations=[
        dict(text=f"Total Revenue: ₹{sales['Net_Revenue'].sum():,.0f}", x=0.01, y=1.12,
             xref="paper", yref="paper", showarrow=False, xanchor="left", font=dict(size=14)),
        dict(text=f"Total Profit: ₹{sales['Profit'].sum():,.0f}", x=0.35, y=1.12,
             xref="paper", yref="paper", showarrow=False, xanchor="left", font=dict(size=14)),
        dict(text=f"Total Units: {sales['Units_Sold'].sum():,}", x=0.67, y=1.12,
             xref="paper", yref="paper", showarrow=False, xanchor="left", font=dict(size=14))
    ]
)
fig.write_html(OUT / "interactive_sales_dashboard.html", include_plotlyjs=True)

# Extra standalone interactive campaign chart
camp_fig = px.bar(campaign.sort_values("Promo_Net_Revenue", ascending=False),
                  x="Promotion_ID", y="Promo_Net_Revenue", color="Revenue_Uplift_Pct",
                  hover_data=["Promo_Name", "Promo_Profit", "Promo_Discount", "Revenue_Uplift_Pct"],
                  title="Campaign-Attributed Revenue and Matched-Baseline Uplift")
camp_fig.write_html(OUT / "campaign_analysis.html", include_plotlyjs=True)

print("Analysis completed.")
print(f"Sales rows: {len(sales):,}; campaigns: {len(promos)}; bridge rows: {len(bridge):,}")
print("Open outputs/interactive_sales_dashboard.html in your browser.")
