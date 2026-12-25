"""Interactive research showcase. No operational flood warnings or real radio claims."""
from pathlib import Path
import json
import sqlite3
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from experiments.communication_stress import compare, SCENARIOS

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="FLOOD-RISE | Research Lab",page_icon="🌊",layout="wide")
st.title("FLOOD-RISE")
st.caption("Freshness-aware semantic communication • Adaptive RIS-OMA/NOMA/RSMA • Distributional RL")
st.warning("Research simulation only. Flood status: NOT_ASSESSED. Not an emergency messaging service.")
page=st.sidebar.radio("Research laboratory",["Overview","USGS observations","Forecasting","Communication laboratory","RL experiments"])

def evidence(defaults):
    choice=st.file_uploader("Upload experiment JSON",type=["json"])
    if choice is not None:
        try: return json.load(choice)
        except (ValueError,UnicodeError) as exc:
            st.error(str(exc)); return None
    for path in defaults:
        if path.is_file():
            st.caption("Local evidence: "+str(path.relative_to(ROOT)))
            try: return json.loads(path.read_text(encoding="utf-8"))
            except (ValueError,OSError) as exc:
                st.error(str(exc))
    return None

@st.cache_data
def simulate(scenario,messages,deadline,seed,relay,ris):
    return compare(scenario,messages,deadline,seed,relay,ris)

if page=="Overview":
    st.subheader("Research architecture")
    st.graphviz_chart('digraph { rankdir=LR; node [shape=box]; USGS -> Freshness -> Forecasting -> Scheduling -> Optimizer -> Receiver; Optimizer [label="RIS / access mode / RL"]; Receiver -> Scheduling [label="Feedback"]; }')
    st.markdown("**Implemented modules:** continuous USGS acquisition, historical replay, forecasting benchmarks, receiver-information utility, semantic scheduling and distributional resource allocation.")
    st.info("Use the separate laboratory pages to inspect evidence. Receiver-aware hydrological scheduling and communication stress tests are not yet one integrated environment.")
    st.markdown("### Demonstration sequence\n1. Inspect cached hydrological measurements.\n2. Compare forecasting baselines.\n3. Degrade communication conditions and disable alternative paths.\n4. Inspect saved RL experiments.")
elif page=="USGS observations":
    st.subheader("Cached continuous observations")
    db=ROOT/"usgs.sqlite"
    if not db.is_file():
        st.info("Collect data with python -m experiments.usgs_continuous before opening this page.")
    else:
        try:
            with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as conn:
                series=pd.read_sql_query("SELECT source,series,variable,unit,COUNT(*) AS records FROM observations GROUP BY source,series,variable,unit",conn)
                st.dataframe(series,hide_index=True,use_container_width=True)
                if not series.empty:
                    i=st.selectbox("Time series",range(len(series)),format_func=lambda i: str(series.iloc[i]["source"])+" | "+str(series.iloc[i]["variable"])+" | "+str(series.iloc[i]["series"]))
                    row=series.iloc[i]
                    df=pd.read_sql_query("SELECT observed_at,value,first_seen,last_seen FROM observations WHERE source=? AND series=? ORDER BY observed_at DESC LIMIT 5000",conn,params=(row.source,row.series))
                    if not df.empty:
                        df["observed_at"]=pd.to_datetime(df.observed_at,utc=True)
                        age=(datetime.now(timezone.utc)-df.observed_at.max()).total_seconds()/3600
                        a,b,c=st.columns(3)
                        a.metric("Latest cached value",f"{df.iloc[0].value:.4g} {row.unit}")
                        b.metric("Observation age",f"{age:.1f} h")
                        c.metric("Cached records",int(row.records))
                        st.line_chart(df.sort_values("observed_at").set_index("observed_at")["value"])
                        st.caption("Last 5,000 cached records; age relative to current UTC, not historical replay. No verified flood threshold.")
        except (sqlite3.Error,ValueError) as exc: st.error(str(exc))
elif page=="Forecasting":
    st.subheader("Forecasting evidence")
    d=evidence([ROOT/"forecasting_results_v3.json",ROOT/"fade_results.json",ROOT/"forecasting_results_v2.json"])
    if d and isinstance(d.get("results"),list):
        df=pd.DataFrame(d["results"])
        needed={"source","variable","method","missing_fraction","mae","rmse","finite_interval_coverage"}
        if not df.empty and needed.issubset(df.columns):
            var=st.selectbox("Variable",sorted(df.variable.unique()))
            f=df[df.variable==var]
            source=st.selectbox("Series",sorted(f.source.unique()))
            f=f[f.source==source]
            metric=st.selectbox("Metric",["mae","rmse","finite_interval_coverage"])
            st.line_chart(f.pivot_table(index="missing_fraction",columns="method",values=metric,aggfunc="mean"))
            st.dataframe(f,hide_index=True,use_container_width=True)
            st.caption("Historical replay evaluation; no operational forecast guarantee.")
            st.json(d.get("config",{}))
        else: st.error("Forecast JSON schema not recognized.")
    else: st.info("Upload forecasting_results_v2.json or fade_results.json.")
elif page=="Communication laboratory":
    st.subheader("User A → User B | synthetic stress test")
    scenario=st.selectbox("Network scenario",list(SCENARIOS),index=1)
    a,b,c=st.columns(3)
    relay=a.checkbox("Relay available",True)
    ris=b.checkbox("RIS available",True)
    deadline=c.slider("Deadline (slots)",2,30,12)
    messages=st.slider("Message trials",100,2000,500,100)
    seed=st.number_input("Random seed",min_value=0,max_value=2**31-1,value=42)
    rows=simulate(scenario,messages,deadline,int(seed),relay,ris)
    df=pd.DataFrame(rows).drop(columns=["first_message_trace"])
    st.bar_chart(df.set_index("policy")[["delivery_percent","confirmed_percent"]])
    st.dataframe(df,hide_index=True,use_container_width=True)
    selected=st.selectbox("Inspect message timeline",[r["policy"] for r in rows])
    st.dataframe(next(r["first_message_trace"] for r in rows if r["policy"]==selected),hide_index=True,use_container_width=True)
    st.download_button("Export simulated results",json.dumps({"scenario":scenario,"deadline_slots":deadline,"messages":messages,"seed":int(seed),"relay":relay,"ris":ris,"simulation_only":True,"results":rows},indent=2),"stress_results.json","application/json")
    st.caption("Each hop or acknowledgement occupies one slot. Probabilities are assumed; policies do not observe hidden current link state. No live communication is performed.")
elif page=="RL experiments":
    st.subheader("Saved distributional RL training")
    summaries=sorted((ROOT/"outputs").glob("*/summary.json"))
    if not summaries:
        st.info("Run python -m experiments.train_flood_rise to generate experiment evidence.")
    else:
        path=st.selectbox("Experiment",summaries,format_func=lambda p:p.parent.name)
        try:
            d=json.loads(path.read_text(encoding="utf-8"))
            a,b,c=st.columns(3)
            for col,key,label in [(a,"evaluation_delivery","Per-slot delivery"),(b,"evaluation_coverage","Conformal coverage"),(c,"packet_delivery_ratio","Queue delivery")]:
                value=d.get(key)
                col.metric(label,f"{100*value:.2f}%" if isinstance(value,(float,int)) else "N/A")
            st.warning("Queued experiments created before the delivery-accounting correction must be rerun.")
            for name in ("training.csv","evaluation.csv"):
                if (path.parent/name).is_file():
                    df=pd.read_csv(path.parent/name)
                    st.markdown("### "+name)
                    if "episode" in df and "reward" in df: st.line_chart(df.set_index("episode")["reward"])
                    st.dataframe(df,hide_index=True,use_container_width=True)
            st.json(d)
        except (ValueError,OSError) as exc: st.error(str(exc))
