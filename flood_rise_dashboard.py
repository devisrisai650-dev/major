"""Local showcase. Historical hydrology and synthetic radio evidence remain separate."""
import json
from datetime import timedelta
from pathlib import Path
import pandas as pd
import streamlit as st
from floodai.historical_freshness import load_csv, HistoricalReplay, timestamp
from floodai.peer_reliability import SCENARIOS, benchmark, trace, simulate

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="FLOOD-RISE | Research console",layout="wide",page_icon="🌊")
st.title("FLOOD-RISE")
st.caption("Freshness-aware semantic communication • Adaptive RIS access • Research console")
st.warning("Research prototype. Historical data are not live flood assessments. Radio results are simulations. NOT_ASSESSED for operational flood risk.")
page=st.sidebar.radio("Research workspace",["Overview","Historical data & freshness","Forecasting evidence","Peer communication lab","RL experiment evidence"])

def json_input(label, names):
    file=st.file_uploader(label,type=["json"],key=label)
    try:
        if file:
            return json.load(file)
        for name in names:
            path=ROOT/name
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError,OSError) as exc:
        st.error(str(exc))
    return None

@st.cache_data
def get_rows(path,modified):
    return load_csv(path)

if page=="Overview":
    st.subheader("Research architecture")
    st.markdown("**USGS observations → chronological replay → freshness and forecasting → semantic scheduling → adaptive RIS resource allocation**")
    st.markdown("**Peer communication lab:** direct / RIS-assisted / two-hop relay, acknowledgements and deadline-limited retries.")
    st.info("These components are separate experiments in this release; the peer lab is not yet controlled by the distributional RL agent.")
    c=st.columns(3)
    c[0].metric("Hydrology","Historical")
    c[1].metric("Radio","Simulated")
    c[2].metric("Flood risk","Not assessed")
    st.write("Use the sidebar to inspect measured historical observations, forecasting metrics, communication stress tests and RL training outputs.")
elif page=="Historical data & freshness":
    p=ROOT/"datasets/reference/observations.csv"
    if not p.exists():
        st.info("Generate datasets/reference/observations.csv using python -m experiments.usgs_replay.")
    else:
        rows=get_rows(str(p),p.stat().st_mtime_ns)
        keys=sorted({(r.source,r.variable,r.unit) for r in rows})
        if not keys:
            st.warning("Dataset is empty.")
        else:
            key=st.selectbox("Series",keys,format_func=lambda k:" | ".join(k))
            series=sorted((r for r in rows if (r.source,r.variable,r.unit)==key),key=lambda r:r.available_at)
            i=st.slider("Replay observation index",0,len(series)-1,0) if len(series)>1 else 0
            delay=st.slider("Additional elapsed minutes",0,360,0)
            tau=st.number_input("Freshness decay timescale (minutes)",min_value=1,value=60)
            threshold=st.number_input("Stale after (minutes)",min_value=1,value=120)
            now=series[i].available_at+timedelta(minutes=delay)
            # Freeze the released prefix to simulate interruption after selected index.
            replay=HistoricalReplay(series[:i+1])
            replay.advance(now)
            s=replay.snapshot(*key,tau_seconds=tau*60,max_age_seconds=threshold*60)
            c=st.columns(4)
            c[0].metric("Replay status",s["status"])
            c[1].metric("Measurement",f"{s['value']:.4f} {key[2]}" if s["value"] is not None else "Missing")
            c[2].metric("Age (min)",round(s["age_seconds"]/60,1) if s["age_seconds"] is not None else "—")
            c[3].metric("Freshness",f"{s['freshness']:.3f}" if s["freshness"] is not None else "—")
            st.caption("Simulated interruption: observations after the selected index are withheld. Availability timestamps may be assumed.")
            frame=pd.DataFrame([{"time":r.observed_at,"value":r.value} for r in series[max(0,i-500):i+1]])
            st.line_chart(frame.set_index("time"))
            st.json(s)
elif page=="Forecasting evidence":
    d=json_input("Upload forecast benchmark JSON",["forecasting_results_v3.json","fade_results.json","forecasting_results_v2.json"])
    if d and d.get("results"):
        df=pd.DataFrame(d["results"])
        required={"variable","source","method","missing_fraction","mae","rmse","finite_interval_coverage"}
        if not required.issubset(df.columns):
            st.error("Unsupported benchmark schema.")
        else:
            series=st.selectbox("Series",sorted(df["source"].unique()))
            df=df[df.source==series]
            metric=st.selectbox("Metric",["mae","rmse","finite_interval_coverage","mean_interval_width"])
            if metric in df:
                st.line_chart(df.pivot_table(index="missing_fraction",columns="method",values=metric))
            st.dataframe(df,use_container_width=True)
            st.caption("Historical forecast evaluation; no claim of FADE superiority. Check source units and test split.")
            st.json(d.get("config",{}))
    else:
        st.info("Upload your existing fade_results.json or forecasting_results_v2.json.")
elif page=="Peer communication lab":
    scenario=st.selectbox("Network scenario",list(SCENARIOS),index=1)
    deadline=st.slider("Deadline (slots)",2,40,12)
    budget=st.slider("Energy budget (abstract units)",0,40,12)
    trials=st.slider("Paired trials",50,1000,200,50)
    seed=int(st.number_input("Random seed",min_value=0,value=42))
    result=benchmark(scenario,trials,seed,deadline,budget)
    df=pd.DataFrame(result).set_index("policy")
    c=st.columns(2)
    for col,policy in zip(c,df.index):
        col.metric(policy+" confirmed delivery",f"{df.loc[policy,'confirmed']:.1%}")
    st.bar_chart(df[["delivery","confirmed"]]*100)
    st.dataframe(df,use_container_width=True)
    policy=st.radio("Inspect one simulated message",["direct","adaptive"],horizontal=True)
    run=simulate(trace(scenario,deadline,seed),policy,deadline,budget,scenario)
    st.write("Confirmed" if run["confirmed"] else "Delivered, unconfirmed" if run["delivered"] else "Not delivered")
    st.dataframe(pd.DataFrame(run["events"]),use_container_width=True)
    st.caption("Per-hop synthetic decoding probabilities, correlated outages and abstract slot/energy costs. No physical radio or emergency-service guarantee.")
else:
    d=json_input("Upload RL summary.json",["outputs/historical_v1/summary.json","outputs/historical_smoke/summary.json","outputs/flood_rise_v2/summary.json","outputs/flood_rise_v1/summary.json"])
    if d:
        st.json(d)
        if "evaluation_mode_counts" in d:
            st.bar_chart(pd.Series(d["evaluation_mode_counts"],name="slots"))
        st.caption("Verify queued runs were generated after the delivery-accounting fix; old per-slot delivery metrics can be invalid.")
    f=st.file_uploader("Upload training.csv or evaluation.csv",type=["csv"])
    if f:
        df=pd.read_csv(f)
        columns=[c for c in ["reward","delivery","coverage","loss"] if c in df]
        if columns:
            st.line_chart(df[columns])
        st.dataframe(df,use_container_width=True)
