"""
Streamlit web UI for the Verification Agent.
"""

import json
import sys
import os

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from agent import VerificationAgent, _default_engine


st.set_page_config(page_title="Verification Agent", page_icon="✅", layout="wide")

st.title("✅ Verification Agent")
st.markdown("Quality assurance layer — validates outputs across format, factual, consistency, and completeness dimensions.")

# Sidebar — history & stats
with st.sidebar:
    st.header("History & Stats")
    if "agent" not in st.session_state:
        try:
            st.session_state["agent"] = VerificationAgent()
        except Exception as e:
            st.error(f"Failed to initialize agent: {e}")
            st.session_state["agent"] = None

    if st.session_state.get("agent"):
        agent = st.session_state["agent"]
        stats = agent.summary_stats()
        st.metric("Total Verifications", stats["total"])
        st.metric("Average Score", f"{stats['avg_score']}/100")
        if stats["by_dimension"]:
            st.caption("Dimension Averages")
            for dim, score in stats["by_dimension"].items():
                st.progress(score / 100, text=f"{dim}: {score}")

        st.divider()
        st.caption("Recent Results")
        history = agent.history(limit=10)
        for r in history:
            meta = r["metadata"]
            score = meta["overall_score"]
            color = "green" if score >= 70 else "orange" if score >= 40 else "red"
            st.markdown(f":{color}[**{score}**] `{meta['timestamp'][:16]}`")

# Main — verification form
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Content to Verify")
    content = st.text_area(
        "Paste the output or content you want verified:",
        height=250,
        placeholder="Enter text, JSON, or any content to run quality checks against...",
    )

with col2:
    st.subheader("Options")
    dimensions = st.multiselect(
        "Dimensions",
        ["format", "factual", "consistency", "completeness"],
        default=["format", "factual", "consistency", "completeness"],
    )
    threshold = st.slider("Pass Threshold", 0.0, 1.0, 0.7, 0.05, format="%.2f")

    # Optional context
    with st.expander("Context (optional)"):
        context_type = st.selectbox("Type", ["None", "Schema", "Requirements", "Custom"])
        context_json = ""
        if context_type == "Schema":
            context_json = st.text_area(
                "JSON Schema",
                placeholder='{"type": "object", "required": ["title", "body"]}',
                height=120,
            )
        elif context_type == "Requirements":
            reqs_raw = st.text_area(
                "Requirements (one per line)",
                placeholder="Must include introduction\nMust have conclusion\nMaximum 500 words",
                height=120,
            )
        elif context_type == "Custom":
            context_json = st.text_area("Custom context (JSON)", height=120)

    run_btn = st.button("Run Verification", type="primary", use_container_width=True)

# Run verification
if run_btn and content and st.session_state.get("agent"):
    agent = st.session_state["agent"]
    context = {}

    if context_type == "Schema" and context_json:
        try:
            context["schema"] = json.loads(context_json)
        except Exception:
            st.error("Invalid JSON schema")
    elif context_type == "Requirements" and reqs_raw:
        context["requirements"] = [r.strip() for r in reqs_raw.split("\n") if r.strip()]
    elif context_type == "Custom" and context_json:
        try:
            context = json.loads(context_json)
        except Exception:
            st.error("Invalid custom context JSON")

    with st.spinner("Verifying..."):
        try:
            result = agent.verify(content, dimensions=dimensions, context=context)
        except Exception as e:
            st.error(f"Verification failed: {e}")
            result = None

    if result:
        score = result["overall_score"]
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("Overall", f"{score}/100")
        dim_scores = {d: result["dimensions"][d]["score"] for d in dimensions if d in result["dimensions"]}
        with col2:
            st.metric("Format", f"{dim_scores.get('format', 'N/A')}")
        with col3:
            st.metric("Factual", f"{dim_scores.get('factual', 'N/A')}")
        with col4:
            st.metric("Consistency", f"{dim_scores.get('consistency', 'N/A')}")
        with col5:
            st.metric("Completeness", f"{dim_scores.get('completeness', 'N/A')}")

        # Dimension breakdown
        st.divider()
        st.subheader("Dimension Details")
        for dim in dimensions:
            if dim in result["dimensions"]:
                data = result["dimensions"][dim]
                with st.expander(f"{dim.capitalize()} — {data['status']} ({data['score']}/100)"):
                    st.write(data.get("details", ""))
                    failures = data.get("failures", [])
                    if failures:
                        st.caption(f"{len(failures)} issue(s):")
                        for f in failures[:5]:
                            if isinstance(f, dict):
                                st.markdown(f"- **{f.get('check', dim)}**: {f.get('reason', str(f))}")
                            else:
                                st.markdown(f"- {f}")

        # JSON view
        with st.expander("Raw JSON Result"):
            st.json(result)

elif run_btn and not st.session_state.get("agent"):
    st.error("Agent not initialized. Check that Ollama is running.")

# Batch mode
st.divider()
st.subheader("Batch Verification")
batch_input = st.text_area(
    "Batch input (one JSON object per line)",
    placeholder='{"content": "First item to verify"}\n{"content": "Second item to verify"}',
    height=100,
)
if st.button("Run Batch") and batch_input and st.session_state.get("agent"):
    items = []
    for line in batch_input.strip().split("\n"):
        line = line.strip()
        if line:
            try:
                items.append(json.loads(line))
            except Exception:
                st.warning(f"Skipping invalid line: {line}")
    if items:
        with st.spinner(f"Verifying {len(items)} items..."):
            try:
                results = st.session_state["agent"].batch_verify(items, dimensions=dimensions)
                for i, r in enumerate(results):
                    st.markdown(f"**Item {i+1}**: Score {r['overall_score']}/100")
            except Exception as e:
                st.error(f"Batch verification failed: {e}")
            finally:
                st.rerun()
