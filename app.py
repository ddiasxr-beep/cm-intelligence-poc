import random
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="CM Intelligence", page_icon="◈", layout="wide")
rng=np.random.default_rng(42); random.seed(42)

@st.cache_data
def build_data():
    regions=["West","Central","South","Northeast"]
    types=["Airport","Stadium","Convention Center","Healthcare","Higher Education","Commercial","Civic"]
    architects=["Northstar Design","CivicForm Architects","Axis Studio","BlueLine Design","Meridian Architecture","UrbanWorks","Vertex Design Group","Horizon Collaborative"]
    arch_factor={"Northstar Design":1.55,"CivicForm Architects":1.25,"Axis Studio":.85,"BlueLine Design":1,"Meridian Architecture":.9,"UrbanWorks":1.1,"Vertex Design Group":.8,"Horizon Collaborative":.95}
    resp_factor={"Northstar Design":1.1,"CivicForm Architects":1.55,"Axis Studio":.85,"BlueLine Design":1,"Meridian Architecture":.9,"UrbanWorks":1.15,"Vertex Design Group":.8,"Horizon Collaborative":.95}
    trade_subs={"Concrete":["StoneBridge Concrete","Atlas Concrete","MetroCast"],"Steel":["IronPeak Steel","Summit Steelworks","Redline Structural"],"Electrical":["VoltWorks Electric","BrightGrid Electric","CorePower Systems"],"Mechanical":["AirFlow Mechanical","ThermalWorks","Prime Mechanical"],"Plumbing":["FlowLine Plumbing","Apex Piping","BlueRiver Plumbing"],"Drywall":["FinishPro Interiors","WallCraft","InteriorBuild"]}
    sub_factor={s:1 for v in trade_subs.values() for s in v}; sub_factor.update({"VoltWorks Electric":1.7,"IronPeak Steel":1.45,"AirFlow Mechanical":1.35,"StoneBridge Concrete":.65})
    projects=[]; rfis=[]; subs=[]
    for i in range(1,73):
        typ=random.choice(types); reg=random.choice(regions); arch=random.choice(architects)
        base={"Airport":650,"Stadium":900,"Convention Center":600,"Healthcare":420,"Higher Education":220,"Commercial":300,"Civic":260}[typ]
        value=max(60,rng.lognormal(np.log(base),.45))*1e6
        target={"Airport":.032,"Stadium":.028,"Convention Center":.030,"Healthcare":.038,"Higher Education":.041,"Commercial":.036,"Civic":.034}[typ]+rng.normal(0,.003)
        complexity=float(np.clip(rng.normal(1,.2),.65,1.5))
        n=int(rng.poisson(max(25,value/1e8*90*arch_factor[arch]*complexity)))
        rfi_cost=0; responses=[]
        for j in range(n):
            resp=max(.5,rng.gamma(2.1,2.2)*resp_factor[arch]*complexity); responses.append(resp)
            cost=rng.uniform(15000,250000)*complexity if rng.random()<.17 else 0; rfi_cost+=cost
            rfis.append([f"P{i:03d}",arch,resp,cost])
        total_issues=0; delay=0
        for trade,names in trade_subs.items():
            sub=random.choice(names); f=sub_factor[sub]
            issues=int(rng.poisson(4*f*complexity)); d=max(0,int(rng.normal(5*f*complexity,5))); total_issues+=issues; delay+=d
            subs.append([f"P{i:03d}",sub,trade,issues,d,value*rng.uniform(.025,.1)])
        schedule=max(0,int((np.mean(responses)-5)*2+delay/3+rng.normal(0,8)))
        erosion=(schedule/365)*.018+(rfi_cost/value)*.3+(total_issues/100)*.008
        forecast=float(np.clip(target-erosion+rng.normal(0,.0025),.005,.065))
        risk=min(100,max(5,schedule/2+rfi_cost/value*1000+total_issues/2.5+max(0,target-forecast)*1000))
        cash_plan=value*rng.uniform(.35,.9); cash_actual=cash_plan*rng.uniform(.9,1.04)
        gcgr=value*.045; gcgr_fc=gcgr*(1+schedule/300+rng.normal(0,.02))
        projects.append([f"P{i:03d}",f"{reg} {typ} Project {i:02d}",reg,typ,f"Client {random.choice('ABCDEFGHIJKL')}",arch,value,target,forecast,schedule,risk,cash_plan,cash_actual,gcgr,gcgr_fc,rfi_cost,total_issues])
    p=pd.DataFrame(projects,columns=["project_id","project_name","region","project_type","client","architect","contract_value","target_margin","forecast_margin","schedule_variance_days","risk_score","planned_cash","actual_cash","gcgr_budget","gcgr_forecast","rfi_cost_impact","issues"])
    r=pd.DataFrame(rfis,columns=["project_id","architect","response_days","cost_impact"])
    s=pd.DataFrame(subs,columns=["project_id","subcontractor","trade","issues","delay_days","subcontract_value"])
    return p,r,s

p,r,s=build_data()

def money(v):
    if abs(v)>=1e9:return f"${v/1e9:,.2f}B"
    if abs(v)>=1e6:return f"${v/1e6:,.1f}M"
    return f"${v:,.0f}"

def analyze(q):
    q=q.lower()
    if "architect" in q and ("cost" in q or "change" in q):
        d=r.groupby("architect").agg(projects=("project_id","nunique"),rfi_cost_impact=("cost_impact","sum"),avg_response_days=("response_days","mean")).reset_index().sort_values("rfi_cost_impact",ascending=False)
        x=d.iloc[0]; return f"{x.architect} has the largest modeled RFI-related cost impact at {money(x.rfi_cost_impact)} across {int(x.projects)} projects.",d
    if "architect" in q or "rfi" in q:
        counts=r.groupby("architect").agg(rfis=("project_id","size"),projects=("project_id","nunique"),avg_response_days=("response_days","mean"),rfi_cost_impact=("cost_impact","sum")).reset_index()
        vals=p.groupby("architect").contract_value.sum().rename("contract_value").reset_index(); d=counts.merge(vals,on="architect"); d["rfis_per_100m"]=d.rfis/(d.contract_value/1e8); d=d.sort_values("rfis_per_100m",ascending=False)
        x=d.iloc[0]; return f"{x.architect} has the highest normalized RFI rate at {x.rfis_per_100m:,.0f} RFIs per $100M across {int(x.projects)} projects. Average response time is {x.avg_response_days:.1f} days.",d
    if "subcontractor" in q or "trade partner" in q:
        d=s.groupby(["subcontractor","trade"]).agg(projects=("project_id","nunique"),issues=("issues","sum"),delay_days=("delay_days","sum")).reset_index(); d["issues_per_project"]=d.issues/d.projects; d=d.sort_values("issues_per_project",ascending=False)
        x=d.iloc[0]; return f"{x.subcontractor} ({x.trade}) has the highest recurring issue rate at {x.issues_per_project:.1f} issues per project across {int(x.projects)} projects.",d
    if "margin" in q or "fee" in q:
        d=p.assign(margin_variance_pct=(p.forecast_margin-p.target_margin)*100).sort_values("margin_variance_pct"); x=d.iloc[0]; return f"{x.project_name} shows the largest modeled margin erosion, {x.margin_variance_pct:.2f} percentage points below target.",d[["project_name","region","project_type","margin_variance_pct","schedule_variance_days","risk_score"]]
    if "cash" in q:
        d=p.assign(cash_variance=p.actual_cash-p.planned_cash).sort_values("cash_variance"); x=d.iloc[0]; return f"{x.project_name} is furthest behind modeled planned cash flow at {money(x.cash_variance)}.",d[["project_name","region","planned_cash","actual_cash","cash_variance","risk_score"]]
    if "gc/gr" in q or "gcgr" in q or "general conditions" in q:
        d=p.assign(gcgr_overrun=p.gcgr_forecast-p.gcgr_budget).sort_values("gcgr_overrun",ascending=False); x=d.iloc[0]; return f"{x.project_name} has the largest modeled GC/GR overrun at {money(x.gcgr_overrun)} above budget.",d[["project_name","region","gcgr_budget","gcgr_forecast","gcgr_overrun","schedule_variance_days"]]
    if "region" in q:
        d=p.groupby("region").agg(projects=("project_id","count"),contract_value=("contract_value","sum"),avg_risk=("risk_score","mean"),avg_schedule_variance=("schedule_variance_days","mean")).reset_index().sort_values("avg_risk",ascending=False); x=d.iloc[0]; return f"{x.region} currently carries the highest modeled average portfolio risk at {x.avg_risk:.0f}/100.",d
    d=p.sort_values("risk_score",ascending=False); x=d.iloc[0]; return f"{x.project_name} is the highest-risk project with a modeled risk score of {x.risk_score:.0f}/100 and {int(x.schedule_variance_days)} days of schedule variance.",d[["project_name","region","project_type","architect","risk_score","schedule_variance_days","forecast_margin"]]

st.markdown("<style>.block-container{padding-top:2rem;max-width:1350px} div[data-testid='stMetric']{border:1px solid #e5e7eb;border-radius:10px;padding:12px}</style>",unsafe_allow_html=True)
st.title("CM Intelligence")
st.caption("Executive intelligence across the Construction Management portfolio · Synthetic demonstration data")
c1,c2,c3,c4=st.columns(4)
c1.metric("Projects",len(p)); c2.metric("Portfolio value",money(p.contract_value.sum())); c3.metric("Avg. risk score",f"{p.risk_score.mean():.0f}/100"); c4.metric("Projects > 55 risk",int((p.risk_score>55).sum()))
st.divider()
questions=["Which architects generate the most RFIs per $100M?","Which architects create the most RFI-related cost impact?","Which subcontractors create the most recurring issues?","Which projects are experiencing the most margin erosion?","Which projects are furthest behind planned cash flow?","Where are GC/GR costs trending above budget?","Which regions are carrying the most portfolio risk?","Which active projects should leadership be paying attention to?"]
left,right=st.columns([1,1.8],gap="large")
with left:
    st.subheader("Ask the business")
    selected=st.radio("Executive prompts",questions,label_visibility="collapsed")
    custom=st.text_input("Or ask a similar question",placeholder="Which subcontractors create the most recurring issues?")
    go=st.button("Analyze",type="primary",use_container_width=True)
with right:
    q=custom if go and custom.strip() else selected
    answer,d=analyze(q)
    st.caption("QUESTION"); st.subheader(q); st.markdown(f"**{answer}**")
    show=d.head(12).copy()
    for col in show.columns:
        if any(k in col for k in ["value","impact","cash","budget","forecast","overrun","contract"] ) and pd.api.types.is_numeric_dtype(show[col]) and "margin" not in col:
            show[col]=show[col].map(money)
    st.dataframe(show,use_container_width=True,hide_index=True)
    raw=d.head(10); nums=[c for c in raw if pd.api.types.is_numeric_dtype(raw[c])]; labels=[c for c in raw if not pd.api.types.is_numeric_dtype(raw[c])]
    if nums and labels:
        preferred=next((c for c in ["rfis_per_100m","issues_per_project","risk_score","margin_variance_pct","cash_variance","gcgr_overrun","avg_risk","rfi_cost_impact"] if c in nums),nums[0]); st.bar_chart(raw[[labels[0],preferred]].set_index(labels[0]))
st.divider(); st.caption("POC only. All projects, companies and performance data are synthetic. The production concept is CM data warehouse → semantic model → executive natural-language intelligence.")
