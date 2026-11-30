"""
HCL Career Shaper - Project 5
Discount and Promotion Impact Analysis
Generates a reproducible synthetic retail dataset and performs analysis.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

OUT = Path(__file__).resolve().parents[1] / "data"
OUT.mkdir(exist_ok=True)
np.random.seed(42)

dates = pd.date_range("2025-01-01", "2025-06-30", freq="D")
products = [
    ("P001", "Wireless Mouse", "Electronics", 799, 0.58),
    ("P002", "Bluetooth Speaker", "Electronics", 1999, 0.55),
    ("P003", "USB-C Hub", "Electronics", 1499, 0.60),
    ("P004", "Running Shoes", "Fashion", 2499, 0.48),
    ("P005", "Backpack", "Fashion", 1299, 0.50),
    ("P006", "Cotton T-Shirt", "Fashion", 699, 0.42),
    ("P007", "Coffee Pack", "Grocery", 399, 0.65),
    ("P008", "Olive Oil", "Grocery", 899, 0.62),
]
stores = ["Delhi", "Mumbai", "Bengaluru"]

campaigns = [
    ("PR01", "New Year Sale", "2025-01-05", "2025-01-20", 15),
    ("PR02", "Republic Day Offer", "2025-01-18", "2025-02-02", 20),
    ("PR03", "Valentine Special", "2025-02-10", "2025-02-16", 10),
    ("PR04", "Spring Mega Sale", "2025-03-10", "2025-03-25", 25),
    ("PR05", "Summer Kickoff", "2025-05-01", "2025-05-18", 18),
]
campaign_df = pd.DataFrame(campaigns, columns=[
    "Promotion_ID","Promotion_Name","Start_Date","End_Date","Advertised_Discount_Pct"
])
campaign_df["Start_Date"] = pd.to_datetime(campaign_df["Start_Date"])
campaign_df["End_Date"] = pd.to_datetime(campaign_df["End_Date"])

rows=[]
sale_key=1
for date in dates:
    for store in stores:
        for pid,pname,category,price,cost_ratio in products:
            active = campaign_df[
                (campaign_df.Start_Date <= date) & (campaign_df.End_Date >= date)
            ]
            # Small chance of no promotion-specific discount despite campaign exposure
            promo_ids = active.Promotion_ID.tolist()
            promo_names = active.Promotion_Name.tolist()
            promo_pct = max(active.Advertised_Discount_Pct.tolist(), default=0)
            if promo_ids and np.random.rand() < 0.08:
                promo_pct = max(0, promo_pct - 5)

            weekend_factor = 1.22 if date.dayofweek >= 5 else 1.0
            store_factor = {"Delhi":1.08,"Mumbai":1.15,"Bengaluru":0.98}[store]
            category_factor = {"Electronics":0.75,"Fashion":1.0,"Grocery":1.25}[category]
            base_units = np.random.poisson(4.2 * weekend_factor * store_factor * category_factor)
            promo_lift = 1 + (promo_pct / 100) * 1.35
            units = int(np.random.poisson(max(0.2, base_units * promo_lift)))
            # A few genuine zero-sales days
            if np.random.rand() < 0.012:
                units = 0

            gross = round(units * price, 2)
            discount = round(gross * promo_pct / 100, 2)
            net = round(gross - discount, 2)
            unit_cost = round(price * cost_ratio, 2)
            cost = round(units * unit_cost, 2)
            profit = round(net - cost, 2)

            rows.append({
                "Sales_Key": sale_key,
                "Date": date,
                "Store": store,
                "Product_ID": pid,
                "Product_Name": pname,
                "Category": category,
                "Units_Sold": units,
                "Unit_Price": price,
                "Unit_Cost": unit_cost,
                "Promo_IDs": "|".join(promo_ids) if promo_ids else "NO_PROMO",
                "Promo_Names": "|".join(promo_names) if promo_names else "No Promotion",
                "Promotion_Flag": 1 if promo_ids else 0,
                "Discount_Pct": promo_pct,
                "Gross_Revenue": gross,
                "Discount_Amount": discount,
                "Net_Revenue": net,
                "Total_Cost": cost,
                "Profit": profit,
            })
            sale_key += 1

sales = pd.DataFrame(rows)

# Inject a small number of extreme revenue days for outlier-detection practice.
eligible = sales.index[(sales.Units_Sold > 0) & (sales.Promotion_Flag == 0)].to_numpy()
outlier_idx = np.random.choice(eligible, size=8, replace=False)
sales.loc[outlier_idx, "Units_Sold"] *= 7
sales.loc[outlier_idx, "Gross_Revenue"] *= 7
sales.loc[outlier_idx, "Discount_Amount"] *= 7
sales.loc[outlier_idx, "Net_Revenue"] *= 7
sales.loc[outlier_idx, "Total_Cost"] *= 7
sales.loc[outlier_idx, "Profit"] *= 7
sales["Injected_Outlier"] = 0
sales.loc[outlier_idx, "Injected_Outlier"] = 1

# Bridge table: one row per sale-promotion relationship.
bridge_rows=[]
for r in sales[["Sales_Key","Promo_IDs"]].itertuples(index=False):
    if r.Promo_IDs != "NO_PROMO":
        for promo_id in r.Promo_IDs.split("|"):
            bridge_rows.append({"Sales_Key":r.Sales_Key,"Promotion_ID":promo_id})
bridge = pd.DataFrame(bridge_rows, columns=["Sales_Key","Promotion_ID"])

sales.to_csv(OUT/"sales_data.csv", index=False)
campaign_df.to_csv(OUT/"promotion_master.csv", index=False)
bridge.to_csv(OUT/"sales_promotion_bridge.csv", index=False)

print(f"Created {len(sales):,} sales rows, {len(campaign_df)} campaigns, "
      f"and {len(bridge):,} sale-promotion bridge rows.")
print("Files saved in the data/ folder.")
