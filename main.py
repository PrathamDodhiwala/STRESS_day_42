from pathlib import Path
import numpy as np, pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
P=Path(__file__).resolve().parent.parent/'reference'
def read(n): return pd.read_csv(P/(n+'.csv'))
def records(d): return d.astype(object).where(pd.notna(d),None).to_dict('records')
loans=read('loan_portfolio'); sec=read('securities_portfolio'); b=read('bank_balance_sheet').iloc[-1]; c=read('capital_assumptions').set_index('parameter').value
L=b.gross_loans; A=b.allowance; D=b.current_deposits+b.savings_deposits+b.term_deposits; F=b.wholesale+b.short_borrowing+b.long_borrowing; G=b.government_securities; C=b.corporate_securities; E=loans.ead.sum(); RW=(loans.ead*loans.risk_weight).sum(); T=c.tier2; CET=b.total_equity-c.deductions; RWA=RW+C*.5+L*.08
params=records(read('scenario_transmission_parameters'))
class Shock(BaseModel):
 loan_growth:float=Field(.06,ge=-.8,le=.8); deposit_growth:float=Field(.06,ge=-.8,le=.8); rate_shock:float=Field(0,ge=-.05,le=.08); pd_multiplier:float=Field(1,ge=.1,le=5); lgd_add:float=Field(0,ge=-.2,le=.5); runoff:float=Field(.08,ge=0,le=.6); operational_multiplier:float=Field(1,ge=0,le=6); spread_shock:float=Field(0,ge=-.05,le=.08)
def simulate(x):
 g,d,r,p,l,u,o,sp=[x[k] for k in ['loan_growth','deposit_growth','rate_shock','pd_multiplier','lgd_add','runoff','operational_multiplier','spread_shock']]
 stressA=(loans.ead*np.minimum(1,loans.pd*p)*np.clip(loans.lgd+l,0,1)).sum(); change=0
 for z in sec.itertuples():
  y=z.yield_rate+r+(sp if z.asset_class=='Corporate' else 0); n=int(z.remaining_maturity); change+=sum(z.face_value*z.coupon/(1+y)**t for t in range(1,n+1))+z.face_value/(1+y)**n-z.face_value
 ll,aa,dd,gg,cc,re,ca=L,A,D,G,C,b.retained_earnings,b.cash; rows=[]
 for q in range(1,13):
  nl=ll*(1+g/4); nd=dd*(1+d/4); na=stressA*nl/L; loss=na-aa; inc=(ll+nl)/2*(.105+.55*r)/4+(gg+cc)*.07/4; exp=(dd+nd)/2*(.045+.6*r)/4+F*(.075+.3*r)/4; nii=inc-exp; fee=nl*.008/4; op=nl*.025/4; oper=nl*.00065*o; mtm=change if q==1 else 0; pretax=nii+fee-op-oper-loss+mtm; tax=max(0,pretax)*.25; profit=pretax-tax; div=max(0,profit)*.2; re+=profit-div; gg+=mtm*G/(G+C); cc+=mtm*C/(G+C); ca+=nd-dd-(nl-ll)+profit+loss-mtm-div
  rwa=RW*nl/L*(1+max(0,p-1)*.08)+cc*.5+nl*.08; ce=b.common_equity+re+b.other_reserves-c.deductions; buffer=ca+gg*.95+cc*.8; out=nd*u+F*.25+(E-L)*nl/L*.25+nl*.005; infl=nl*.015; net=max(0,out-min(infl,.75*out)); diff=ca+gg+cc+nl-na+b.other_assets+b.ppe-nd-F-b.other_liabilities-b.common_equity-re-b.other_reserves
  rows.append(dict(quarter=q,loan_balance=nl,deposits=nd,interest_income=inc,interest_expense=exp,nii=nii,nim_annual=4*nii/((ll+nl)/2+gg+cc),fee_income=fee,operating_expense=op,credit_loss_expense=loss,market_pnl=mtm,operational_loss=oper,tax=tax,net_profit=profit,dividends=div,retained_earnings=re,cet1=ce,tier2=T,rwa=rwa,cet1_ratio=ce/rwa,car=(ce+T)/rwa,capital_shortfall=max(0,.115*rwa-ce-T,.08*rwa-ce),cash=ca,liquid_buffer=buffer,liquidity_coverage_proxy=buffer/net if net else None,liquidity_shortfall=max(0,out-infl-buffer),balance_difference=diff)); ll,aa,dd=nl,na,nd
 return rows
def validate():
 ref=read('expected_integrated_stress_results'); count=0; maxerr=0; fail=0
 for x in params:
  a=pd.DataFrame(simulate(x)); e=ref[ref.scenario==x['scenario']].reset_index(drop=True); cols=[k for k in a if k!='quarter']; err=np.abs(a[cols].to_numpy()-e[cols].to_numpy()); count+=err.size; fail+=int((err>1e-7).sum()); maxerr=max(maxerr,float(err.max()))
 return dict(count=count,failed=fail,max_error=maxerr)
VALID=validate()
app=FastAPI(title='STRESS | Resilience studio')
@app.get('/api/data')
def data():
 return dict(params=params,opening=records(read('expected_capital_metrics'))[0],balance=records(read('bank_balance_sheet')),summary=__import__('json').loads((P/'summary.json').read_text()),validation=VALID,reverse=records(read('expected_reverse_stress_results')),actions=records(read('expected_management_actions')),credit=records(read('expected_credit_stress')),market=records(read('expected_market_stress')),liquidity=records(read('expected_liquidity_stress')),repricing=records(read('expected_interest_rate_risk')))
@app.post('/api/simulate')
def run(x:Shock): return simulate(x.model_dump() if hasattr(x,'model_dump') else x.dict())
@app.get('/api/export')
def export(): return Response(read('expected_integrated_stress_results').to_csv(index=False),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=reference_scenarios.csv'})
app.mount('/',StaticFiles(directory=Path(__file__).parent/'static',html=True),name='static')
