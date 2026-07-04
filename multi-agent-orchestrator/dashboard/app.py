import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import time

import pandas as pd
import plotly.express as px
import streamlit as st

from core.storage import create_task, get_conn, get_task_with_plan
from utils.redis_client import get_redis


redis = get_redis()
MONITOR_CHANNEL = "monitor_events"


# -----------------------------
# Status badge
# -----------------------------
def status_badge(status: str):
    status = (status or "").upper()
    COLORS = {
        "PENDING": "gray",
        "RUNNING": "blue",
        "SUCCESS": "green",
        "FAILED": "red",
        "SKIPPED": "orange",
        "COMPLETED": "green",
        "RECOVERING": "purple",
        "PLANNING": "blue",
    }
    color = COLORS.get(status, "gray")
    return (
        f"<span style='background-color:{color}; padding:4px 8px; "
        f"border-radius:6px; color:white; font-size:12px;'>{status}</span>"
    )


def fetch_all_tasks():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, description, status, created_at, updated_at "
        "FROM tasks ORDER BY created_at DESC"
    )
    rows = cur.fetchall()
    conn.close()
    return pd.DataFrame(rows, columns=["id", "description", "status", "created_at", "updated_at"])


# Subscribe once and reuse across reruns
if "pubsub" not in st.session_state:
    pubsub = redis.pubsub()
    pubsub.subscribe(MONITOR_CHANNEL)
    st.session_state["pubsub"] = pubsub
    st.session_state["events"] = []


def poll_events():
    pubsub = st.session_state["pubsub"]
    # Drain whatever's available without blocking
    for _ in range(100):
        message = pubsub.get_message(timeout=0)
        if not message:
            break
        if message["type"] == "message":
            try:
                event = json.loads(message["data"])
                st.session_state["events"].append(event)
            except Exception:
                pass


def build_gantt_for_task(task_id):
    events = [e for e in st.session_state["events"] if e.get("task_id") == task_id and e.get("step_id")]
    if not events:
        return None

    rows = []
    for step_id in {e["step_id"] for e in events}:
        step_events = sorted(
            (e for e in events if e["step_id"] == step_id),
            key=lambda x: x["timestamp"],
        )
        rows.append({
            "Step": step_id[:8],
            "Start": step_events[0]["timestamp"],
            "Finish": step_events[-1]["timestamp"],
            "Status": step_events[-1]["status"],
        })

    df = pd.DataFrame(rows)
    fig = px.timeline(
        df,
        x_start="Start", x_end="Finish", y="Step", color="Status",
        color_discrete_map={
            "RUNNING": "blue", "SUCCESS": "green", "FAILED": "red",
            "RECOVERING": "purple", "PENDING": "gray", "COMPLETED": "green",
        },
        title="Step execution timeline",
    )
    fig.update_yaxes(autorange="reversed")
    return fig


# -----------------------------
# UI
# -----------------------------
st.set_page_config(page_title="Multi-Agent Orchestrator", layout="wide")
st.title("Multi-Agent Orchestrator Dashboard")
st.caption("Live tasks, plans, step execution, and event stream")

# Sidebar
st.sidebar.header("Create new task")
description = st.sidebar.text_area(
    "Task description",
    placeholder="e.g., back up all services and verify integrity",
)
if st.sidebar.button("Create task"):
    if description.strip():
        new_id = create_task(description.strip())
        st.sidebar.success(f"Created {new_id}")
    else:
        st.sidebar.error("Description cannot be empty.")

refresh_rate = st.sidebar.slider("Auto-refresh (seconds)", 1, 10, 3)


# Drain events from Redis into session state
poll_events()

# Tasks
st.subheader("All tasks")
tasks_df = fetch_all_tasks()

if tasks_df.empty:
    st.info("No tasks yet — create one from the sidebar.")
else:
    display = tasks_df.copy()
    display["status"] = display["status"].apply(status_badge)
    st.write(display.to_html(escape=False, index=False), unsafe_allow_html=True)

    selected_task = st.selectbox("Inspect task", tasks_df["id"].tolist(), index=0)
    if selected_task:
        st.subheader("Task details")
        data = get_task_with_plan(selected_task)
        st.write(f"**Description:** {data['description']}")
        st.markdown(f"**Status:** {status_badge(data['status'])}", unsafe_allow_html=True)
        st.write(f"**Created:** {data['created_at']}")
        st.write(f"**Updated:** {data['updated_at']}")

        if data.get("plan"):
            st.subheader("Plan")
            st.write(f"Plan ID: {data['plan']['id']}")
            st.write(f"Created: {data['plan']['created_at']}")
            steps = data["plan"]["steps"]
            if steps:
                st.subheader("Steps")
                steps_df = pd.DataFrame(steps)
                steps_df["status"] = steps_df["status"].apply(status_badge)
                st.write(steps_df.to_html(escape=False, index=False), unsafe_allow_html=True)
            else:
                st.info("No steps yet.")
        else:
            st.info("No plan generated yet for this task.")

        st.subheader("Gantt timeline")
        fig = build_gantt_for_task(selected_task)
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No timeline data yet for this task.")


# Event stream
st.subheader("Event stream")
events = st.session_state["events"]
if not events:
    st.info("No events yet.")
else:
    events_df = pd.DataFrame(events).tail(50)
    events_df["status"] = events_df["status"].apply(status_badge)
    st.write(events_df.to_html(escape=False, index=False), unsafe_allow_html=True)


# Auto-refresh
time.sleep(refresh_rate)
st.rerun()
