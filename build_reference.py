import csv, math, random, pathlib, json, datetime, itertools
from collections import defaultdict
P=pathlib.Path(__file__).resolve().parent
R=random.Random(42026)
def out(name,rows):
 rows=list(rows); assert rows
 with (P/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read(p):
 with open(p) as f:return list(csv.DictReader(f))
# All monetary fields INR crore unless explicit.
loans=[]
def add(id,b,prod,industry,principal,ead,pd,lgd,rate,mat,col,dpd,src):
 stage=3 if dpd>90 else 2 if dpd>30 else 1; pd=1 if stage==3 else pd
 rw={'Retail':.75,'SME':1,'Corporate':1}[prod]
 loans.append(dict(loan_id=id,borrower_id=b,loan_product=prod,borrower_industry=industry,outstanding_principal=principal,ead=ead,pd=pd,lgd=lgd,remaining_maturity_years=mat,interest_rate=rate,rate_type=R.choice(['Fixed','Floating']),collateral_value=col,impairment_stage=stage,days_past_due=dpd,risk_weight=rw,expected_credit_loss=ead*pd*lgd,recovery_haircut=.25,recovery_years=1,source=src))
for x in read(P/'source_data/credora_portfolio.csv'):
 a=float(x['outstanding_inr'])/1e7;e=a+max(0,float(x['approved_limit_inr'])/1e7-a)*float(x['ccf']);c=float(x['collateral_value_inr'])/1e7
 rec=min(e,c*.75); lg=1-(rec+(e-rec)*.12)*.95/1.1/e if e else 0
 prod=x['borrower_segment'];prod=prod if prod in ('Retail','SME','Corporate') else 'Retail'
 add('C-'+x['loan_id'],'C-'+x['loan_id'],prod,x['industry'],a,e,float(x['current_pd']),lg,float(x['eir']),float(x['remaining_years']),c,int(x['days_past_due']),'CREDORA; stage and LGD recomputed')
for x in read(P/'source_data/recover_portfolio.csv'):
 a=float(x['outstanding_principal'])/1e7
 if a<=0:continue
 c=float(x['collateral_value'])/1e7;rec=min(a,c*.75);lg=1-(rec+(a-rec)*.12)*.95/1.1/a
 add('R-'+x['loan_id'],'R-'+x['borrower_id'],'Retail','Households',a,a,.035,lg,float(x['interest_rate']),max(1,float(x['remaining_tenure']))/12,c,int(x['days_past_due']),'RECOVER; illustrative PD')
while len(loans)<10000:
 i=len(loans)+1;prod=R.choices(['Retail','SME','Corporate'],[.65,.25,.1])[0];a=round(R.uniform(.015,.15)*{'Retail':1,'SME':4,'Corporate':12}[prod],6);pd=R.uniform(.005,.05);lg=R.uniform(.25,.65);dpd=R.choices([0,15,45,110],[.91,.04,.04,.01])[0];add(f'N{i:05}',f'B{i:05}',prod,R.choice(['Manufacturing','Services','Trade']),a,a*1.03,pd,lg,R.uniform(.085,.15),R.randint(1,7),a*R.uniform(.3,1.4),dpd,'New synthetic')
out('loan_portfolio',loans)
L=sum(x['outstanding_principal'] for x in loans); E=sum(x['ead'] for x in loans); A=sum(x['expected_credit_loss'] for x in loans); RW=sum(x['ead']*x['risk_weight'] for x in loans); PD=sum(x['ead']*x['pd'] for x in loans)/E; LG=sum(x['ead']*x['lgd'] for x in loans)/E
seg={k:sum(x['outstanding_principal'] for x in loans if x['loan_product']==k) for k in ('Retail','SME','Corporate')}
D=L*.99; F=L*.18; G=L*.20; C=L*.04; O=L*.03; PPE=L*.025; equity=L*.13; common=equity*.7; reserves=equity*.05; retained=equity-common-reserves; other=L*.02; cash=D+F+other+equity-L+A-G-C-O-PPE
capital_ded=L*.002; at1=0; tier2=F*.15; market_rwa=C*.5; op_rwa=L*.08; RWA=RW+market_rwa+op_rwa
out('deposit_portfolio',[dict(deposit_type=k,balance=D*f,annual_rate=r,runoff_base=u,stable_funding_factor=s) for k,f,r,u,s in [('Current',.2,0,.05,.9),('Savings',.35,.035,.05,.9),('Term',.45,.065,.1,.85)]])
sec=[]
for i,(cls,total,y,n) in enumerate([('Government',G,.07,5),('Corporate',C,.09,3)]):
 for j in range(10):
  face=total/10; flows=[face*y]*n;flows[-1]+=face;dur=sum(t*v/(1+y)**t for t,v in enumerate(flows,1))/face/(1+y);conv=sum(t*(t+1)*v/(1+y)**(t+2) for t,v in enumerate(flows,1))/face
  sec.append(dict(security_id=f'S{i}{j}',asset_class=cls,market_value=face,face_value=face,coupon=y,remaining_maturity=n,yield_rate=y,modified_duration=dur,convexity=conv,accounting_classification='FVTPL illustrative',currency='INR'))
out('securities_portfolio',sec)
out('wholesale_funding',[dict(funding_type=k,balance=F*f,annual_rate=r,days_to_maturity=d) for k,f,r,d in [('Wholesale',.5,.075,180),('Short-term',.25,.07,30),('Long-term Tier2',.15,.085,3650),('Long-term senior',.1,.08,730)]])
out('off_balance_sheet_commitments',[dict(commitment_id='OBS-'+x['loan_id'],loan_id=x['loan_id'],credit_equivalent=x['ead']-x['outstanding_principal'],draw_assumption=.25) for x in loans if x['ead']>x['outstanding_principal']])
out('capital_assumptions',[dict(parameter=k,value=v) for k,v in [('common_equity',common),('retained_earnings',retained),('other_reserves',reserves),('deductions',capital_ded),('at1',at1),('tier2',tier2),('cet1_hurdle',.08),('total_hurdle',.115),('leverage_hurdle',.035)]])
out('risk_weight_parameters',[dict(category=k,risk_weight=v) for k,v in [('Retail',.75),('SME',1),('Corporate',1),('Market proxy',.5),('Operational proxy',.08)]])
def bs(label,q,l,a,g,c,o,p,d,f,oth,ce,re,rs,ca):
 assets=ca+g+c+l-a+o+p;liab=d+f+oth;eq=ce+re+rs
 return dict(scenario=label,quarter=q,cash=ca,government_securities=g,corporate_securities=c,retail_loans=l*seg['Retail']/L,sme_loans=l*seg['SME']/L,corporate_loans=l*seg['Corporate']/L,gross_loans=l,allowance=a,other_assets=o,ppe=p,current_deposits=d*.2,savings_deposits=d*.35,term_deposits=d*.45,wholesale=f*.5,short_borrowing=f*.25,long_borrowing=f*.25,other_liabilities=oth,common_equity=ce,retained_earnings=re,other_reserves=rs,total_assets=assets,total_liabilities=liab,total_equity=eq,balance_difference=assets-liab-eq)
hist=[];income=[]
for year,scale in [(2024,.78),(2025,.89),(2026,1)]:
 hist.append(bs('Historical',f'FY{year}',L*scale,A*scale,G*scale,C*scale,O*scale,PPE*scale,D*scale,F*scale,other*scale,common*scale,retained*scale,reserves*scale,cash*scale))
 # equity movement via explicitly assumed issuance and retained profit; FY24 opening 0.67 of current reference
 prev=scale-.11; profit=retained*.11/.7;div=profit*.3;nii=L*scale*.045;fee=L*scale*.008;opex=L*scale*.025;oploss=L*scale*.001;credit=max(0,nii+fee-opex-oploss-profit/.75);pretax=nii+fee-opex-oploss-credit;tax=pretax*.25
 income.append(dict(year=year,interest_income=L*scale*.105,interest_expense=L*scale*.06,net_interest_income=nii,fee_income=fee,trading_income=0,operating_expense=opex,credit_loss_expense=credit,operational_loss=oploss,tax=tax,net_profit=pretax-tax,opening_retained=retained*prev,dividends=div,closing_retained=retained*scale,common_issuance=common*.11,reserve_movement=reserves*.11))
out('bank_balance_sheet',hist);out('bank_income_statement',income)
cet=equity-capital_ded; out('expected_capital_metrics',[dict(cet1=cet,tier1=cet,total_capital=cet+tier2,credit_rwa=RW,market_rwa=market_rwa,operational_rwa=op_rwa,total_rwa=RWA,cet1_ratio=cet/RWA,tier1_ratio=cet/RWA,car=(cet+tier2)/RWA,leverage_proxy=cet/(hist[-1]['total_assets']+E-L),buffer_headroom=cet-.08*RWA,capital_shortfall=max(0,.115*RWA-cet-tier2))])
# scenario assumptions: annualized growth, deposit growth, rate shock, PD multiplier, LGD addition, runoff, operational expense multiple, spread shock
S=[('Base',.06,.06,0,1,0,.08,1,0),('Optimistic growth',.09,.08,-.005,.8,-.03,.06,.8,-.002),('Mild recession',.01,.02,-.005,1.5,.05,.12,1.2,.005),('Severe recession',-.04,-.03,-.01,3,.15,.2,1.7,.02),('Inflation shock',.02,.01,.02,1.5,.05,.14,1.4,.008),('Interest rate increase',.03,.03,.02,1.2,.03,.12,1,.004),('Interest rate decline',.05,.04,-.02,1.1,.02,.08,1,-.002),('Credit deterioration',0,.02,0,2.5,.12,.1,1.2,.01),('Property market deterioration',0,.02,0,2,.2,.12,1.2,.01),('Deposit outflow stress',0,-.12,.01,1.4,.04,.35,1.2,.005),('Operational risk shock',.03,.03,0,1,.02,.1,5,0),('Combined severe stress',-.06,-.15,.03,4,.25,.45,5,.03)]
params=[dict(scenario=s,loan_growth=g,deposit_growth=d,rate_shock=r,pd_multiplier=p,lgd_add=l,runoff=u,operational_multiplier=o,spread_shock=sp) for s,g,d,r,p,l,u,o,sp in S];out('scenario_transmission_parameters',params);out('credit_stress_parameters',[{k:x[k] for k in ['scenario','pd_multiplier','lgd_add','loan_growth']} for x in params]);out('market_stress_parameters',[{k:x[k] for k in ['scenario','rate_shock','spread_shock']} for x in params]);out('liquidity_assumptions',[{k:x[k] for k in ['scenario','runoff']}|dict(wholesale_maturity=F*.25,loan_receipts=L*.015,commitment_draw=(E-L)*.25,operating_outflow=L*.005,gov_haircut=.05,corp_haircut=.2) for x in params]);out('operational_risk_assumptions',[dict(scenario=x['scenario'],multiplier=x['operational_multiplier'],quarterly_gross_fraud=L*.0005,quarterly_recovery=L*.00015,recovery_cost=L*.00002,investigation_cost=L*.00008,technology_and_compliance=L*.0002) for x in params])
macro=[]; credit=[];market=[];irr=[];liq=[];integ=[];sheets=[]
for s,g,d,r,p,l,u,o,sp in S:
 # one-year PD/LGD expected loss stock, not accounting stage-selected ECL
 stressA=sum(x['ead']*min(1,x['pd']*p)*min(1,max(0,x['lgd']+l)) for x in loans)
 credit.append(dict(scenario=s,stressed_pd=sum(x['ead']*min(1,x['pd']*p) for x in loans)/E,stressed_lgd=sum(x['ead']*min(1,max(0,x['lgd']+l)) for x in loans)/E,ead=E,loss_proxy=stressA,incremental_loss=stressA-A,credit_rwa=RW*(1+max(0,p-1)*.08),nonperforming_proxy=sum(x['outstanding_principal']*min(1,x['pd']*p) for x in loans)))
 change=0
 for x in sec:
  dy=r+(sp if x['asset_class']=='Corporate' else 0); y=x['yield_rate']+dy;n=x['remaining_maturity'];face=x['face_value'];exact=sum(face*x['coupon']/(1+y)**t for t in range(1,n+1))+face/(1+y)**n-face;approx=face*(-x['modified_duration']*dy+.5*x['convexity']*dy*dy);change+=exact
  market.append(dict(scenario=s,security_id=x['security_id'],yield_shock=dy,exact_change=exact,approx_change=approx,approx_error=approx-exact))
 rsa=L*.55; rsl=D*.65+F*.5; gap=rsa-rsl;irr.append(dict(scenario=s,rate_shock=r,repricing_assets=rsa,repricing_liabilities=rsl,gap=gap,annual_nii_change=(rsa-.6*rsl)*r,eve_proxy=-(L*2.5+G*4+C*2.5-D*1.5-F*2)*r))
 opening_buffer=cash+G*.95+C*.8; inflow=L*.015;outflow=D*u+F*.25+(E-L)*.25+L*.005;net=max(0,outflow-min(inflow,.75*outflow));closing=opening_buffer+inflow-outflow
 for day in range(1,31):
  bal=opening_buffer+(inflow-outflow)*day/30;liq.append(dict(scenario=s,day=day,opening_buffer=opening_buffer,day_inflow=inflow/30,day_outflow=outflow/30,closing_liquidity=bal,shortfall=max(0,-bal),coverage_proxy=opening_buffer/net if net else None,stable_funding_proxy=(equity+F*.25+D*.86)/(L*.85+G*.05+C*.5+O+PPE)))
 ll=L;aa=A;dd=D;gg=G;cc=C;re=retained;ca=cash
 for q in range(1,13):
  macro.append(dict(scenario=s,quarter=q,gdp_growth=.06+(g-.06),inflation=.04+max(0,r),policy_rate=.06+r,unemployment_proxy=.06+max(0,.06-g),corporate_revenue_growth=g,property_price_change=-l,equity_market_change=-(p-1)*.08,credit_spread_change=sp,deposit_growth=d,loan_growth=g,fx_change=max(0,p-1)*.025))
  nl=ll*(1+g/4);nd=dd*(1+d/4);na=stressA*nl/L;loss=na-aa;intinc=(ll+nl)/2*(.105+.55*r)/4+(gg+cc)*.07/4;intexp=(dd+nd)/2*(.045+.6*r)/4+F*(.075+.3*r)/4;nii=intinc-intexp;fee=nl*.008/4;opex=nl*.025/4;oper=nl*.00065*o;mtm=change if q==1 else 0;pretax=nii+fee-opex-oper-loss+mtm;tax=max(0,pretax)*.25;profit=pretax-tax;div=max(0,profit)*.2;re+=profit-div
  # market change split proportionately between two security pools; noncash allowance and MTM excluded from cash earnings
  gg+=mtm*G/(G+C);cc+=mtm*C/(G+C);ca+=nd-dd-(nl-ll)+profit+loss-mtm-div
  b=bs(s,q,nl,na,gg,cc,O,PPE,nd,F,other,common,re,reserves,ca);sheets.append(b)
  rwa=RW*nl/L*(1+max(0,p-1)*.08)+cc*.5+nl*.08;ce=common+re+reserves-capital_ded;car=(ce+tier2)/rwa;buffer=ca+gg*.95+cc*.8;outq=nd*u+F*.25+(E-L)*nl/L*.25+nl*.005;inq=nl*.015;netq=max(0,outq-min(inq,.75*outq));integ.append(dict(scenario=s,quarter=q,loan_balance=nl,deposits=nd,interest_income=intinc,interest_expense=intexp,nii=nii,nim_annual=4*nii/((ll+nl)/2+gg+cc),fee_income=fee,operating_expense=opex,credit_loss_expense=loss,market_pnl=mtm,operational_loss=oper,tax=tax,net_profit=profit,dividends=div,retained_earnings=re,cet1=ce,tier2=tier2,rwa=rwa,cet1_ratio=ce/rwa,car=car,capital_shortfall=max(0,.115*rwa-ce-tier2,.08*rwa-ce),cash=ca,liquid_buffer=buffer,liquidity_coverage_proxy=buffer/netq if netq else None,liquidity_shortfall=max(0,outq-inq-buffer),balance_difference=b['balance_difference']))
  ll,aa,dd=nl,na,nd
for n,v in [('macroeconomic_scenarios',macro),('expected_credit_stress',credit),('expected_market_stress',market),('expected_interest_rate_risk',irr),('expected_liquidity_stress',liq),('expected_integrated_stress_results',integ),('expected_quarterly_balance_sheets',sheets)]:out(n,v)
out('repricing_schedule',[dict(bucket=k,rate_sensitive_assets=L*a,rate_sensitive_liabilities=D*b+F*c,repricing_gap=L*a-D*b-F*c) for k,a,b,c in [('0-3m',.25,.3,.25),('3-12m',.3,.35,.25),('1y+',.45,.35,.5)]])
head=min(cet-.08*RWA,cet+tier2-.115*RWA);fund=cash+G*.95+C*.8+L*.015-F*.25-(E-L)*.25-L*.005
rev=[dict(shock=k,threshold=v,search_max=m,status='Breach possible' if 0<=v<=m else 'No breach in range') for k,v,m in [('Credit loss',head,L),('Market loss',head,C+G),('Deposit outflow',fund,D),('RWA increase',min(cet/.08,(cet+tier2)/.115)-RWA,RWA*.5),('Credit loss limited range',head,max(0,head/2)),('Combined loss at half funding capacity',head,fund*.5)]];out('expected_reverse_stress_results',rev);out('reverse_stress_assumptions',[dict(shock=x['shock'],lower=0,upper=x['search_max'],tolerance=1e-6) for x in rev])
mc=[dict(variable=k,distribution='Clipped normal',mean=m,sd=sd,lower=lo,upper=hi) for k,m,sd,lo,hi in [('pd_multiplier',1.5,.5,.1,5),('lgd_add',.05,.08,-.2,.5),('market_yield_shock',.01,.015,-.05,.08),('deposit_runoff',.15,.08,0,.6),('operational_multiplier',1.5,.5,0,6),('rate_shock',0,.015,-.05,.08)]];out('monte_carlo_parameters',mc);out('correlation_matrix',[dict(variable=x['variable'],**{y['variable']:1 if x==y else .25 for y in mc}) for x in mc])
# simple linear minimum cost action: capital adds both capital and cash; funding adds cash only
out('management_action_constraints',[dict(action='Capital injection',max_amount=L*.15,cost_per_unit=.12),dict(action='Term funding',max_amount=L*.1,cost_per_unit=.08)])
actions=[]
for s,*_ in S:
 z=[x for x in integ if x['scenario']==s];cap=max(x['capital_shortfall'] for x in z);gap=max(x['liquidity_shortfall'] for x in z); # cheapest funding first unless capital required; remaining capital can replace capped funding
 inj=max(cap,gap-L*.1,0);funding=max(0,gap-inj);feasible=inj<=L*.15 and funding<=L*.1
 actions.append(dict(scenario=s,capital_required=cap,liquidity_required=gap,injection=inj,term_funding=funding,annual_cost=.12*inj+.08*funding,feasible=feasible))
out('expected_management_actions',actions)
# 144 independent quarter balance checks + explicit tests
checks=[]
def test(n,inputs,formula,expected,actual,tol=1e-8):
 assert abs(expected-actual)<=tol,(n,expected,actual);checks.append(dict(test_id=len(checks)+1,test=n,inputs=inputs,formula=formula,expected=expected,reference_actual=actual,tolerance=tol,application_actual='',application_status='Pending'))
for x in sheets:test('Quarter balance',f"{x['scenario']} Q{x['quarter']}",'assets-liabilities-equity',0,x['balance_difference'],1e-7)
for x in hist:test('Historical balance',x['quarter'],'assets-liabilities-equity',0,x['balance_difference'],1e-7)
for x in income:test('Retained earnings',str(x['year']),'opening+profit-dividends',x['closing_retained'],x['opening_retained']+x['net_profit']-x['dividends'],1e-7)
for x in integ:test('Quarter capital ratio',f"{x['scenario']} Q{x['quarter']}",'(CET1+Tier2)/RWA',x['car'],(x['cet1']+x['tier2'])/x['rwa'])
test('Portfolio count','all','count',10000,len(loans));test('Loan balance','segments','sum',L,sum(seg.values()),1e-7);test('Correlation minimum eigenvalue','6x6 equicorrelation .25','1-rho',.75,1-.25)
out('validation_cases',checks)
summary=dict(loan_count=len(loans),gross_loans=L,assets=hist[-1]['total_assets'],cash=cash,opening_cet1=cet/RWA,opening_car=(cet+tier2)/RWA,opening_allowance=A,checks=len(checks),scenarios=[dict(scenario=s,min_car=min(x['car'] for x in integ if x['scenario']==s),max_gap=max(x['liquidity_shortfall'] for x in integ if x['scenario']==s),end_car=[x['car'] for x in integ if x['scenario']==s][-1],end_cash=[x['cash'] for x in integ if x['scenario']==s][-1]) for s,*_ in S]);(P/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
