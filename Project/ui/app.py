from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")


st.set_page_config(page_title="Browser Automation UI", layout="wide")


@st.cache_data(show_spinner=False)
def fetch_history() -> list[dict[str, Any]]:
    response = requests.get(f"{API_BASE_URL}/history", timeout=10)
    response.raise_for_status()
    return response.json()


@st.cache_data(show_spinner=False)
def fetch_report(report_id: int) -> dict[str, Any]:
    response = requests.get(f"{API_BASE_URL}/report/{report_id}", timeout=10)
    response.raise_for_status()
    return response.json()


st.title("Browser Automation Dashboard")

page = st.sidebar.radio("Pages", ["Dashboard", "Run Test", "History", "Reports"])

if page == "Dashboard":
    st.subheader("Execution status")
    st.info("Use the Run Test page to execute a workflow and inspect the results.")

    st.subheader("Screenshots")
    screenshots_dir = Path("screenshots")
    if screenshots_dir.exists():
        image_files = [
            path
            for path in sorted(screenshots_dir.glob("**/*"))
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        ]
        if image_files:
            for image_path in image_files:
                st.image(str(image_path))
        else:
            st.write("No screenshots available.")
    else:
        st.write("No screenshots directory found.")

elif page == "Run Test":
    st.subheader("Run Test")
    url = st.text_input("Website URL")
    if st.button("Run"):
        if not url:
            st.error("Please provide a URL.")
        else:
            with st.spinner("Running workflow..."):
                response = requests.post(f"{API_BASE_URL}/run", json={"url": url}, timeout=30)
            if response.ok:
                payload = response.json()
                st.success("Execution completed")
                st.json(payload)
            else:
                st.error(response.text)

elif page == "History":
    st.subheader("History")
    try:
        history = fetch_history()
        st.table(history)
    except requests.RequestException as exc:
        st.error(str(exc))

elif page == "Reports":
    st.subheader("Reports")
    report_id = st.number_input("Report ID", min_value=1, step=1)
    if st.button("Load Report"):
        try:
            report = fetch_report(int(report_id))
            st.json(report)
        except requests.RequestException as exc:
            st.error(str(exc))
