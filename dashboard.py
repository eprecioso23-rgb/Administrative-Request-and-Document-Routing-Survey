"""
ADSSU Administrative Request & Document Routing - Insights Dashboard (Capstone 1)
Run with:  streamlit run dashboard.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import mining as m

st.set_page_config(page_title="Document Routing Survey Dashboard",
                   page_icon="🗂️", layout="wide")

DEFAULT_FILE = Path("data/survey_responses.xlsx")


@st.cache_data
def load(file_or_path) -> pd.DataFrame:
    name = getattr(file_or_path, "name", str(file_or_path)).lower()
    raw = pd.read_csv(file_or_path) if name.endswith(".csv") else pd.read_excel(file_or_path)
    return m.clean_survey(raw)


def bar(data, x, y, **kw):
    fig = px.bar(data, x=x, y=y, orientation="h", **kw)
    fig.update_layout(yaxis=dict(autorange="reversed", title=None), margin=dict(l=0, r=0, t=30, b=0))
    return fig


# ---------------------------------------------------------------- sidebar --
st.title("🗂️ Administrative Requests & Document Routing")
st.caption("ADSSU Capstone 1 - where do student requests slow down, and why?")

with st.sidebar:
    st.header("Data")
    up = st.file_uploader("Upload survey export (.xlsx / .csv)", type=["xlsx", "xls", "csv"])
    only_valid = st.checkbox("Only ADSSU students who have requested a service", True,
                             help="Removes respondents who said they are not a student or "
                                  "never requested a service.")

source = up if up else (DEFAULT_FILE if DEFAULT_FILE.exists() else None)
if source is None:
    st.info("Upload the Google Forms export in the sidebar, or place it at "
            f"`{DEFAULT_FILE}` to load it automatically.")
    st.stop()

df_all = load(source)
df = m.valid_requesters(df_all) if only_valid else df_all.copy()
excluded = len(df_all) - len(df)

with st.sidebar:
    st.header("Filters")
    for col, label in [("college", "College"), ("year_level", "Year level"),
                       ("office", "Office approached"), ("service_type", "Service / document"),
                       ("submission", "Submission method")]:
        if col in df and df[col].notna().any():
            picked = st.multiselect(label, sorted(df[col].dropna().unique()), placeholder="All")
            if picked:
                df = df[df[col].isin(picked)]

if df.empty:
    st.warning("No responses match the current filters.")
    st.stop()

n = len(df)
if n < 30:
    st.warning(f"Only **{n}** responses analyzed. Treat results as descriptive and preliminary; "
               "percentages move a lot with each added respondent.")
if only_valid and excluded:
    st.caption(f"{excluded} response(s) excluded (not a student, or never requested a service).")

K = m.kpis(df)
c = st.columns(6)
c[0].metric("Responses", K["responses"])
c[1].metric("Ease of process (1-5)", f"{K['ease']:.2f}")
c[2].metric("Staff helpfulness (1-5)", f"{K['helpfulness']:.2f}")
c[3].metric("Smooth experience", f"{K['smooth']:.0f}%")
c[4].metric("Had delays", f"{K['delayed']:.0f}%", help="Yes or Sometimes; 'Not sure' excluded")
c[5].metric("Request not completed", f"{K['unresolved']:.0f}%",
            help="Pending, not completed, or rejected")

tabs = st.tabs(["Overview", "Routing flow", "Delays & challenges", "Offices & services",
                "Association rules", "Prediction", "Clusters", "Data & export"])

# ---------------------------------------------------------------- Overview --
with tabs[0]:
    a, b, d = st.columns(3)
    with a:
        st.subheader("Overall experience")
        vc = df["experience_short"].value_counts().reset_index()
        vc.columns = ["experience", "count"]
        st.plotly_chart(px.pie(vc, names="experience", values="count", hole=0.45),
                        width="stretch")
    with b:
        st.subheader("Request status")
        st.plotly_chart(bar(m.ordered_counts(df, "request_status"), "count", "request_status",
                            text="count"), width="stretch")
    with d:
        st.subheader("Services requested")
        sc = df["service_type"].value_counts().reset_index()
        sc.columns = ["service", "count"]
        st.plotly_chart(bar(sc, "count", "service", text="count"), width="stretch")
    a, b = st.columns(2)
    with a:
        st.subheader("Office approached")
        oc = df["office"].value_counts().reset_index()
        oc.columns = ["office", "count"]
        st.plotly_chart(bar(oc, "count", "office", text="count"), width="stretch")
    with b:
        st.subheader("How requests were submitted")
        sm = df["submission"].value_counts().reset_index()
        sm.columns = ["method", "count"]
        st.plotly_chart(bar(sm, "count", "method", text="count"), width="stretch")

# ------------------------------------------------------------ Routing flow --
with tabs[1]:
    st.subheader("How requests move through offices")
    options = {"Submission method": "submission", "Office approached": "office",
               "Referred to another office": "referred", "Offices visited": "offices_visited",
               "Request status": "request_status", "Overall experience": "experience_short"}
    chosen = st.multiselect("Stages (left to right)", list(options),
                            default=["Office approached", "Referred to another office",
                                     "Request status"])
    if len(chosen) >= 2:
        labels, src, tgt, val = m.sankey_data(df, [options[x] for x in chosen])
        fig = go.Figure(go.Sankey(node=dict(label=labels, pad=18, thickness=16),
                                  link=dict(source=src, target=tgt, value=val)))
        fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Pick at least two stages.")

    st.subheader("Does being referred or visiting several offices hurt the experience?")
    a, b = st.columns(2)
    for flag, label, holder in [("referred_flag", "Referred to another office", a),
                                ("multi_office", "Visited 2+ offices", b)]:
        with holder:
            st.write(f"**{label}**")
            st.dataframe(m.compare_flag(df, flag, ["ease", "helpfulness",
                                                   "processing_time_level"]),
                         width="stretch")
    st.caption("processing_time_level: 0 = same day, 1 = 1-3 days, 2 = 4-7 days, "
               "3 = 1-2 weeks, 4 = more than 2 weeks. 'Not sure' answers are left out.")

# ------------------------------------------------------ Delays & challenges --
with tabs[2]:
    a, b = st.columns(2)
    with a:
        st.subheader("Time to process the request")
        st.plotly_chart(px.bar(m.ordered_counts(df, "processing_time"), x="processing_time",
                               y="count", text="count"), width="stretch")
        st.subheader("Wait for first response")
        st.plotly_chart(px.bar(m.ordered_counts(df, "first_response"), x="first_response",
                               y="count", text="count"), width="stretch")
    with b:
        st.subheader("Challenges encountered")
        st.plotly_chart(bar(m.multi_counts(df["challenges"]), "% of respondents", "option",
                            text="count"), width="stretch")
        st.subheader("Main reason for delay")
        dr = df["delay_reason"].value_counts().reset_index()
        dr.columns = ["reason", "count"]
        st.plotly_chart(bar(dr, "count", "reason", text="count",
                            color_discrete_sequence=["#e6550d"]), width="stretch")
    a, b = st.columns(2)
    with a:
        st.subheader("Status updates received")
        st.plotly_chart(px.bar(m.ordered_counts(df, "status_updates"), x="status_updates",
                               y="count", text="count"), width="stretch")
    with b:
        st.subheader("Requirements clearly explained?")
        st.plotly_chart(px.bar(m.ordered_counts(df, "requirements_clarity"),
                               x="requirements_clarity", y="count", text="count"),
                        width="stretch")
    st.caption("Challenges are multi-select, so percentages add up to more than 100%.")

# -------------------------------------------------------- Offices & services --
with tabs[3]:
    groupers = {"Office": "office", "Service / document": "service_type",
                "College": "college", "Year level": "year_level",
                "Submission method": "submission"}
    g = st.selectbox("Compare by", list(groupers))
    summ = m.group_summary(df, groupers[g])
    st.dataframe(summ, width="stretch")
    small = summ[summ["n"] < 5]
    if len(small):
        st.caption(f"Groups with fewer than 5 responses ({', '.join(map(str, small.index))}) "
                   "are too small to compare reliably.")
    heat = summ[summ["n"] >= 3].drop(columns="n")
    if len(heat) >= 2:
        st.plotly_chart(px.imshow(heat.T, text_auto=True, aspect="auto",
                                  color_continuous_scale="RdYlGn_r"), width="stretch")
        st.caption("Percent columns: higher is worse for delayed / referred / 2+ offices / "
                   "not completed, and better for smooth. Colors use one scale for quick scanning.")

# -------------------------------------------------------- Association rules --
with tabs[4]:
    st.subheader("What tends to go together?")
    st.write("Rules of the form **if A, then B**. *Confidence* = how often B happens when A does; "
             "*lift* above 1 means B is more likely than usual when A is present.")
    B = m.binary_matrix(df)
    a, b, d = st.columns(3)
    sup = a.slider("Minimum support", 0.05, 0.5, 0.15, 0.05,
                   help="Share of all respondents in which both A and B occur")
    conf = b.slider("Minimum confidence", 0.3, 1.0, 0.6, 0.05)
    target = d.multiselect("Outcome (then ...)",
                           ["Experienced delays", "Request not completed", "Smooth experience",
                            "Referred to another office", "Visited 2+ offices"],
                           default=["Experienced delays", "Request not completed",
                                    "Smooth experience"])
    rules = m.association_rules(B, sup, conf, target or None)
    if rules.empty:
        st.info("No rules at these thresholds. Lower support or confidence.")
    else:
        st.dataframe(rules.head(30), width="stretch", hide_index=True)
    st.caption("With few respondents, a rule may rest on only 4-6 people (see 'cases'). "
               "Use rules to form hypotheses, not conclusions.")

# -------------------------------------------------------------- Prediction --
with tabs[5]:
    st.subheader("What predicts a smooth, on-time, or completed request?")
    tgt_map = {"Smooth experience": "smooth", "Experienced delays": "delayed_flag",
               "Request not completed": "unresolved"}
    a, b = st.columns(2)
    tgt_label = a.selectbox("Predict", list(tgt_map))
    depth = b.slider("Tree depth", 1, 4, 3)
    target_col = tgt_map[tgt_label]
    feats = st.multiselect("Process factors used", m.PROCESS_FEATURES, default=m.PROCESS_FEATURES,
                           format_func=lambda f: m.FEATURE_LABELS.get(f, f))
    res = m.fit_tree(df, feats, target_col, max_depth=depth) if feats else None
    if res is None:
        st.warning("Not enough variation or responses to fit a model (need at least 10 rows "
                   "and 2 of each outcome).")
    else:
        a, b = st.columns(2)
        a.metric("Cross-validated accuracy", f"{res['cv_accuracy'] * 100:.0f}%")
        b.metric("Baseline (always guess the majority)", f"{res['baseline'] * 100:.0f}%")
        if res["cv_accuracy"] <= res["baseline"]:
            st.warning("The tree does not beat the baseline, so these factors do not reliably "
                       "predict this outcome in this sample.")
        imp = res["importances"].reset_index()
        imp.columns = ["factor", "importance"]
        imp["factor"] = imp["factor"].map(lambda f: m.FEATURE_LABELS.get(f, f))
        st.plotly_chart(bar(imp[imp.importance > 0], "importance", "factor",
                            title="Factor importance"), width="stretch")
        st.code(res["rules"], language="text")
        st.caption("class 1 = outcome present. Small samples overfit; treat as a hint about "
                   "where to look, not a forecast.")

# ---------------------------------------------------------------- Clusters --
with tabs[6]:
    st.subheader("Request experience profiles (K-Means)")
    if n < 8:
        st.warning("Need at least 8 responses to cluster.")
    else:
        feats = st.multiselect("Features", m.CLUSTER_FEATURES, default=m.CLUSTER_FEATURES,
                               format_func=lambda f: m.FEATURE_LABELS.get(f, f), key="cf")
        kk = st.slider("Number of clusters", 2, min(5, n - 1), 3)
        res = m.cluster_requests(df, feats, kk) if len(feats) >= 2 else None
        if res is None:
            st.warning("Pick at least two features and a smaller number of clusters.")
        else:
            labels, sil, xy = res
            plot = pd.DataFrame(xy, columns=["PC1", "PC2"], index=labels.index)
            plot["cluster"] = labels.astype(str)
            a, b = st.columns(2)
            with a:
                st.plotly_chart(px.scatter(plot, x="PC1", y="PC2", color="cluster",
                                           title="Clusters (PCA projection)"), width="stretch")
                st.metric("Silhouette score", f"{sil:.2f}",
                          help="Closer to 1 = well separated; below 0.25 = weak structure")
            with b:
                prof = df.loc[labels.index, feats].apply(pd.to_numeric, errors="coerce") \
                         .groupby(labels).mean().round(2)
                prof.insert(0, "size", labels.value_counts().sort_index())
                prof.columns = ["size"] + [m.FEATURE_LABELS.get(f, f) for f in feats]
                st.write("Average value per cluster")
                st.dataframe(prof.T, width="stretch")
            st.session_state["clustered"] = df.join(labels)

# ---------------------------------------------------------- Data & export --
with tabs[7]:
    out = st.session_state.get("clustered", df)
    st.dataframe(out, width="stretch")
    st.download_button("⬇ Download cleaned data (CSV)",
                       out.to_csv(index=False).encode("utf-8"),
                       "document_routing_cleaned.csv", "text/csv")
