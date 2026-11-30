"""Capital360 reproducible exploratory analysis. No raw individual Findex data used.
Run: python analyze.py --kiva /path/kiva_loans.csv --findex /path/GlobalFindexDatabase2025.csv
All environmental results are unvalidated rule-screened historical signals, not measured impacts.
"""
import argparse, json, re
from pathlib import Path
import numpy as np
import pandas as pd
import pycountry
P=Path(__file__).resolve().parent
# Narrow evidence patterns; overlapping categories are not double counted.
PATTERNS={
 'Recycling and reuse':r'\b(?:recycl\w*|upcycl\w*|second[ -]?hand|used clothing|used shoes)\b',
 'Water efficiency':r'\b(?:drip irrigation|water[ -](?:saving|efficient)|rainwater (?:harvest\w*|collect\w*|catchment))\b',
 'Energy efficiency':r'\b(?:energy[ -](?:saving|efficient)|fuel[ -](?:saving|efficient)|efficient cookstove\w*|improved cookstove\w*)\b',
 'Food loss prevention':r'\b(?:food preservation|preserv\w* food|food waste|prevent food spoilage|reduce food spoilage)\b',
 'Waste-to-resource':r'\b(?:bio[ -]?digester\w*|composting|waste[ -]to[ -]energy|waste collection|waste management)\b',
}
CLEAN=r'\b(?:solar|photovoltaic|biogas|renewable energy)\b'
def codes(c):
 if c=='XK':return 'XKX'
 if not isinstance(c,str):return None
 x=pycountry.countries.get(alpha_2=c);return x.alpha_3 if x else None

def main():
 p=argparse.ArgumentParser();p.add_argument('--kiva',required=True);p.add_argument('--findex',required=True);p.add_argument('--out',type=Path,default=P/'data');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 d=pd.read_csv(a.kiva,usecols=['id','loan_amount','funded_amount','country','country_code','sector','use','posted_time','funded_time','borrower_genders']);assert d.id.is_unique
 d['year']=pd.to_datetime(d.posted_time,utc=True,errors='coerce').dt.year
 d['code']=d.country_code.map({x:codes(x) for x in d.country_code.dropna().unique()});d.loc[d.country.eq('Namibia')&d.code.isna(),'code']='NAM'
 d['gap']=(d.loan_amount-d.funded_amount).clip(lower=0);d['under']=d.gap.gt(0);d['text_available']=d['use'].fillna('').str.strip().ne('');text=d['use'].fillna('').str.lower()
 matches=pd.DataFrame({k:text.str.contains(v,regex=True) for k,v in PATTERNS.items()});d['direct']=matches.any(axis=1);d['clean']=text.str.contains(CLEAN,regex=True)
 d['category']=np.select([matches.sum(axis=1).gt(1), *[matches[k] for k in PATTERNS],d.clean,~d.text_available],['Multiple direct signals',*PATTERNS,'Clean energy only (adjacent)','Missing description'],default='Other / no narrow match')
 d['scope']=np.select([d.direct,d.clean,~d.text_available],['Direct SDG 12 candidate','Clean energy only (adjacent)','Missing description'],default='Other / no narrow match')
 def agg(x,keys):
  return x.groupby(keys,dropna=False).agg(loans=('id','size'),requested_usd=('loan_amount','sum'),funded_usd=('funded_amount','sum'),positive_gap_usd=('gap','sum'),underfunded=('under','sum')).reset_index().assign(underfunded_rate=lambda z:z.underfunded/z.loans)
 scope=agg(d,['scope']);scope.to_csv(a.out/'portfolio.csv',index=False)
 bycat=agg(d,['category']);bycat.to_csv(a.out/'categories.csv',index=False)
 agg(d,['year','scope']).to_csv(a.out/'annual.csv',index=False)
 agg(d,['sector','scope']).to_csv(a.out/'sectors.csv',index=False)
 # Country analysis: preserve missing Findex data; 2017 is partial Kiva year.
 k=agg(d[d.code.notna()],['code','country','year','scope']);k.to_csv(a.out/'country_year_scope.csv',index=False)
 cols=['codewb','countrynewwb','year','group','group2','account_t_d','fiaccount_t_d','mobileaccount_t_d','g20_any','fin22a','fin22e','pop_adult']
 f=pd.read_csv(a.findex,usecols=cols,low_memory=False);f=f[(f.group=='all')&(f.group2=='all')&f.year.isin([2014,2017,2024])].copy();f=f.drop(columns=['group','group2']);assert not f.duplicated(['codewb','year']).any()
 # Only retain genuine Kiva-matched economy codes (no global / income aggregates).
 f=f[f.codewb.isin(d.code.dropna().unique())];f.to_csv(a.out/'findex_context.csv',index=False)
 hist=d[d.year.isin([2014,2017])&d.code.notna()].copy();m=hist.merge(f[['codewb','year','fiaccount_t_d']],left_on=['code','year'],right_on=['codewb','year'],how='left',validate='many_to_one',indicator=True);assert len(m)==len(hist)
 coverage=m.groupby('year').agg(eligible=('id','size'),matched=('codewb','count'),account_covered=('fiaccount_t_d','count')).reset_index();coverage.to_csv(a.out/'join_coverage.csv',index=False)
 # Historical comparison: full posting years only; excludes missing descriptions and adjacent-only clean energy.
 # Compare narrow candidates with other non-matched descriptions in common strata of country/sector/year/amount band.
 c=d[d.year.isin([2014,2015,2016])&d.text_available&d.code.notna()&d.scope.isin(['Direct SDG 12 candidate','Other / no narrow match'])].copy()
 c['amount_band']=pd.cut(c.loan_amount,[-np.inf,250,500,1000,2000,np.inf],labels=False)
 s=c.groupby(['code','sector','year','amount_band','direct'],observed=True).under.agg(['size','mean']).unstack('direct');s=s.dropna();s=s[(s[('size',False)]>=10)&(s[('size',True)]>=3)]
 w=s[('size',True)];adj={'direct_rate':float(np.average(s[('mean',True)],weights=w)),'comparison_rate':float(np.average(s[('mean',False)],weights=w)),'matched_strata':len(s),'direct_matched':int(w.sum()),'direct_eligible':int(c.direct.sum()),'comparison_matched':int(s[('size',False)].sum()),'scope':'2014–2016; >=3 direct candidates and >=10 comparison records per country-sector-year-amount stratum; candidate-weighted; descriptive, not causal.'}
 # Gap histogram supports exact greedy allocation of complete historical gaps without publishing descriptions or IDs.
 gap=d[d.direct & d.under].groupby(['country','category','gap']).size().rename('count').reset_index();gap.to_csv(a.out/'gap_histogram.csv',index=False)
 # Funded speed on complete records only, conditional selection acknowledged.
 posted=pd.to_datetime(d.posted_time,utc=True,errors='coerce');funded=pd.to_datetime(d.funded_time,utc=True,errors='coerce');days=(funded-posted).dt.total_seconds()/86400
 d['funding_days']=days.where((days>=0)&~d.under)
 speed=d.groupby('scope').funding_days.agg(['count','median']).reset_index();speed.to_csv(a.out/'funding_speed.csv',index=False)
 totals={'loans':len(d),'requested_usd':float(d.loan_amount.sum()),'funded_usd':float(d.funded_amount.sum()),'positive_gap_usd':float(d.gap.sum()),'underfunded':int(d.under.sum()),'direct_countries':int(d.loc[d.direct,'country'].nunique()),'comparison':adj,'limitations':['Rule screening is exploratory and unvalidated; narrow matches can include false positives and miss relevant loans.','Entire loan amounts are associated with stated purposes, not verified environmental spending; mixed purposes are not separated.','Gaps are recorded snapshots, not denied finance or live investable opportunities.','2017 is partial; 2014–2016 sensitivity comparison does not guarantee fully observed campaign outcomes.','Findex indicators describe country populations, not Kiva borrowers. 2024 is separate contemporary context.']}
 (a.out/'summary.json').write_text(json.dumps(totals,indent=2));print(scope.to_string(index=False));print(bycat.to_string(index=False));print(coverage.to_string(index=False));print(json.dumps(adj,indent=2));print(speed.to_string(index=False))
if __name__=='__main__':main()
