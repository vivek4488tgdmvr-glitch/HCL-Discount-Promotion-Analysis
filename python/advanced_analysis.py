"""Advanced statistical and commercial analysis for HCL Project 5.
Run from any directory: python python/advanced_analysis.py
Synthetic academic data; observational comparisons are not causal estimates.
"""
from pathlib import Path
import warnings
import numpy as np
import pandas as pd
from scipy import stats
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / 'data', ROOT / 'outputs'
OUT.mkdir(exist_ok=True)
s = pd.read_csv(DATA/'sales_data.csv', parse_dates=['Date'])
p = pd.read_csv(DATA/'promotion_master.csv', parse_dates=['Start_Date','End_Date'])
b = pd.read_csv(DATA/'sales_promotion_bridge.csv')

# Executive KPI scorecard
kpis = pd.DataFrame([
 ('Sales records', len(s)), ('Total units sold', s.Units_Sold.sum()),
 ('Gross revenue', s.Gross_Revenue.sum()), ('Discount investment', s.Discount_Amount.sum()),
 ('Net revenue', s.Net_Revenue.sum()), ('Gross profit', s.Profit.sum()),
 ('Overall profit margin %', 100*s.Profit.sum()/s.Net_Revenue.sum()),
 ('Promotion sales rows', int(s.Promotion_Flag.sum())),
 ('Promotion share of sales rows %', 100*s.Promotion_Flag.mean()),
 ('Zero-sales records', int(s.Units_Sold.eq(0).sum())),
 ('Known injected outliers', int(s.Injected_Outlier.sum()))
], columns=['KPI','Value'])
kpis.to_csv(OUT/'advanced_executive_kpis.csv', index=False)

# Discount bands: commercial efficiency and observed performance
bins=[-0.001,0,5,10,15,20,100]
labels=['0%','>0–5%','>5–10%','>10–15%','>15–20%','>20%']
s['Discount_Band']=pd.cut(s.Discount_Pct,bins=bins,labels=labels,include_lowest=True,right=True)
disc=(s.groupby('Discount_Band',observed=False).agg(Records=('Sales_Key','count'),Units=('Units_Sold','sum'),
      Revenue=('Net_Revenue','sum'),Discount=('Discount_Amount','sum'),Profit=('Profit','sum')).reset_index())
disc['Profit_Margin_Pct']=np.where(disc.Revenue!=0,disc.Profit/disc.Revenue*100,np.nan)
disc['Revenue_Per_Record']=disc.Revenue/disc.Records.replace(0,np.nan)
disc.to_csv(OUT/'discount_effectiveness.csv',index=False)

# Statistical comparison. Welch's t-test handles unequal variances; not causal proof.
rows=[]
for metric in ['Net_Revenue','Units_Sold','Profit']:
    a=s.loc[s.Promotion_Flag.eq(1),metric].dropna()
    c=s.loc[s.Promotion_Flag.eq(0),metric].dropna()
    test=stats.ttest_ind(a,c,equal_var=False,nan_policy='omit')
    rows.append((metric,len(a),a.mean(),a.std(ddof=1),len(c),c.mean(),c.std(ddof=1),
                 a.mean()-c.mean(),float(test.statistic),float(test.pvalue)))
tests=pd.DataFrame(rows,columns=['Metric','Promotion_N','Promotion_Mean','Promotion_SD','No_Promotion_N','No_Promotion_Mean','No_Promotion_SD','Mean_Difference','Welch_t_statistic','P_value'])
tests['Significance_At_5pct']=tests.P_value.lt(.05)
tests.to_csv(OUT/'welch_t_test_results.csv',index=False)

# Matched baseline by product, store and weekday. Average profit comparison added.
s['Weekday']=s.Date.dt.day_name()
base=(s[s.Promotion_Flag.eq(0)].groupby(['Product_ID','Store','Weekday'],as_index=False)
      .agg(Base_Revenue=('Net_Revenue','mean'),Base_Profit=('Profit','mean'),Base_Units=('Units_Sold','mean')))
exposed=s[s.Promotion_Flag.eq(1)].merge(b,on='Sales_Key',how='inner').merge(base,on=['Product_ID','Store','Weekday'],how='left')
# A sale can be exposed to multiple campaigns; campaign-attributed totals are non-additive.
camp=(exposed.groupby('Promotion_ID',as_index=False).agg(Exposed_Rows=('Sales_Key','nunique'),
      Attributed_Revenue=('Net_Revenue','sum'),Attributed_Profit=('Profit','sum'),Attributed_Discount=('Discount_Amount','sum'),
      Promo_Avg_Revenue=('Net_Revenue','mean'),Baseline_Avg_Revenue=('Base_Revenue','mean'),
      Promo_Avg_Profit=('Profit','mean'),Baseline_Avg_Profit=('Base_Profit','mean'),
      Promo_Avg_Units=('Units_Sold','mean'),Baseline_Avg_Units=('Base_Units','mean')))
camp=camp.merge(p[['Promotion_ID','Promotion_Name','Advertised_Discount_Pct']],on='Promotion_ID',how='left')
for metric,actual,baseline in [('Revenue','Promo_Avg_Revenue','Baseline_Avg_Revenue'),('Profit','Promo_Avg_Profit','Baseline_Avg_Profit'),('Units','Promo_Avg_Units','Baseline_Avg_Units')]:
    camp[f'{metric}_Uplift_Pct']=np.where(camp[baseline].ne(0),(camp[actual]-camp[baseline])/camp[baseline]*100,np.nan)
camp['Attributed_Profit_Margin_Pct']=np.where(camp.Attributed_Revenue.ne(0),camp.Attributed_Profit/camp.Attributed_Revenue*100,np.nan)
camp.to_csv(OUT/'advanced_campaign_scorecard.csv',index=False)

# Segment diagnostics
segment=(s.groupby(['Store','Category'],as_index=False).agg(Units=('Units_Sold','sum'),Revenue=('Net_Revenue','sum'),Profit=('Profit','sum'),Discount=('Discount_Amount','sum')))
segment['Profit_Margin_Pct']=np.where(segment.Revenue.ne(0),segment.Profit/segment.Revenue*100,np.nan)
segment.to_csv(OUT/'store_category_scorecard.csv',index=False)

# Correlation matrix for numeric commercial variables
num=s[['Units_Sold','Unit_Price','Discount_Pct','Gross_Revenue','Discount_Amount','Net_Revenue','Total_Cost','Profit']]
num.corr(numeric_only=True).to_csv(OUT/'commercial_correlation_matrix.csv')

# Advanced interactive dashboard
fig=make_subplots(rows=2,cols=2,subplot_titles=('Revenue and profit by discount band','Campaign revenue vs profit uplift','Store × category profit margin','Promotion vs non-promotion distributions'),specs=[[{'type':'xy'},{'type':'xy'}],[{'type':'xy'},{'type':'xy'}]])
fig.add_trace(go.Bar(x=disc.Discount_Band.astype(str),y=disc.Revenue,name='Net revenue'),row=1,col=1)
fig.add_trace(go.Bar(x=disc.Discount_Band.astype(str),y=disc.Profit,name='Profit'),row=1,col=1)
fig.add_trace(go.Scatter(x=camp.Revenue_Uplift_Pct,y=camp.Profit_Uplift_Pct,text=camp.Promotion_Name,mode='markers+text',textposition='top center',name='Campaign'),row=1,col=2)
for st in segment.Store.unique():
    z=segment[segment.Store.eq(st)]
    fig.add_trace(go.Bar(x=z.Category,y=z.Profit_Margin_Pct,name=st),row=2,col=1)
for flag,name in [(0,'No promotion'),(1,'Promotion')]:
    z=s.loc[s.Promotion_Flag.eq(flag),'Net_Revenue']
    fig.add_trace(go.Box(y=z,name=name,boxmean=True),row=2,col=2)
fig.update_layout(title='Advanced Discount & Promotion Intelligence | Vivek Kumar',height=950,barmode='group',template='plotly_white')
fig.update_xaxes(title_text='Discount band',row=1,col=1); fig.update_yaxes(title_text='Amount (₹)',row=1,col=1)
fig.update_xaxes(title_text='Revenue uplift (%)',row=1,col=2); fig.update_yaxes(title_text='Profit uplift (%)',row=1,col=2)
fig.update_xaxes(title_text='Category',row=2,col=1); fig.update_yaxes(title_text='Profit margin (%)',row=2,col=1)
fig.update_yaxes(title_text='Net revenue per record (₹)',row=2,col=2)
fig.write_html(OUT/'advanced_analytics_dashboard.html',include_plotlyjs=True)

# Plain-language interpretation sheet for presentation/viva
notes=[
('Business question','Do promotions improve profitable performance, or only increase discounted sales volume?'),
('Method 1: matched baseline','Promotion observations are compared with non-promotion averages for the same product, store and weekday.'),
('Method 2: Welch t-test','Compares mean revenue, units and profit between promotion and non-promotion rows without assuming equal variances.'),
('Method 3: discount bands','Groups records by discount depth and compares revenue, profit and margin.'),
('Method 4: segmentation','Compares store-category combinations to find stronger and weaker commercial segments.'),
('Method 5: correlation','Shows linear association between selected numeric variables; correlation does not establish causation.'),
('Important limitation','Synthetic observational data; campaign exposure overlaps; no campaign media/operating cost is supplied, so true campaign ROI cannot be calculated.'),
('Decision rule','Prefer campaigns that improve matched-baseline profit and maintain healthy margin, not merely those with the highest revenue.')]
pd.DataFrame(notes,columns=['Section','Explanation']).to_csv(OUT/'advanced_methodology_and_viva_notes.csv',index=False)
print('Advanced analysis completed:',len(s),'sales rows;',len(camp),'campaigns.')
print('Outputs: advanced dashboard, KPI scorecard, discount bands, Welch tests, campaign scorecard, segment scorecard, correlation and viva notes.')
