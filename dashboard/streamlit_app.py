import os
import time

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
STORE_ID = os.getenv("STORE_ID", "ST1008")

st.set_page_config(page_title="Store Intelligence", layout="wide")

st.title("Store Intelligence Dashboard")

refresh = st.sidebar.slider("Refresh interval seconds", 2, 30, 5)
auto_refresh = st.sidebar.checkbox("Auto refresh", value=True)

def get_json(path: str):
    try:
        response = requests.get(f"{API_BASE_URL}{path}", timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        return {"error": str(exc)}

health = get_json("/health")
metrics = get_json(f"/stores/{STORE_ID}/metrics")
funnel = get_json(f"/stores/{STORE_ID}/funnel")
heatmap = get_json(f"/stores/{STORE_ID}/heatmap")
anomalies = get_json(f"/stores/{STORE_ID}/anomalies")
events = get_json(f"/stores/{STORE_ID}/events/recent")

if "error" in health:
    st.error(f"API unavailable: {health['error']}")
else:
    st.sidebar.success(f"API: {health.get('status', 'unknown')}")
    st.sidebar.caption(f"Database: {health.get('database', 'unknown')}")

if "error" in metrics:
    st.error(f"Metrics unavailable: {metrics['error']}")
else:
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Visitors Today", metrics.get("unique_visitors", 0))
    col2.metric("Conversion Rate", f"{metrics.get('conversion_rate', 0) * 100:.1f}%")
    col3.metric("Current Queue Depth", metrics.get("current_queue_depth", 0))
    col4.metric("Avg Queue Wait", f"{metrics.get('avg_queue_wait_ms', 0):,.0f} ms")

    col5, col6, col7 = st.columns(3)
    col5.metric("Revenue", f"Rs {metrics.get('revenue_inr', 0):,.0f}")
    col6.metric("Avg Basket", f"Rs {metrics.get('avg_basket_value_inr', 0):,.0f}")
    col7.metric("Data Confidence", f"{metrics.get('data_confidence', 0) * 100:.1f}%")

    left, right = st.columns([1, 1])

    with left:
        st.subheader("Funnel")
        funnel_rows = funnel.get("stages", []) if "error" not in funnel else []
        st.dataframe(funnel_rows, use_container_width=True)

        st.subheader("Heatmap")
        heatmap_rows = heatmap.get("zones", []) if "error" not in heatmap else []
        st.dataframe(heatmap_rows, use_container_width=True)

    with right:
        st.subheader("Active Anomalies")
        active_anomalies = anomalies.get("anomalies", []) if "error" not in anomalies else []
        if active_anomalies:
            st.dataframe(active_anomalies, use_container_width=True)
        else:
            st.success("No active anomalies")

        st.subheader("Last 20 Events")
        recent_events = events.get("events", []) if "error" not in events else []
        st.dataframe(recent_events, use_container_width=True)

if auto_refresh:
    time.sleep(refresh)
    st.rerun()