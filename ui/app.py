import os
import subprocess
import time
from typing import Optional

import requests
import streamlit as st
import sys
from pathlib import Path

# Ensure project root is on sys.path for package imports when Streamlit runs from a different CWD
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.oci_genai import OciGenAIClient
from agents.orchestrator import LeaveOrchestrator


BACKEND_URL = os.getenv("LEAVE_BACKEND_URL", "http://127.0.0.1:8000")


def ensure_backend_running() -> None:
    try:
        requests.get(f"{BACKEND_URL}/health", timeout=1)
        return
    except Exception:
        pass
    # Start backend as a subprocess (non-blocking) if not already running
    # Use uvicorn with the current venv's python -m
    st.sidebar.info("Starting backend server...")
    subprocess.Popen([
        "/u01/venv/bin/python", "-m", "uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Wait briefly for it to come up
    for _ in range(20):
        try:
            time.sleep(0.3)
            requests.get(f"{BACKEND_URL}/health", timeout=1)
            return
        except Exception:
            continue


def init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []  # list of {role, content}


def main():
    st.set_page_config(page_title="OCI GenAI Leave Assistant", page_icon="🧑‍💼", layout="centered")
    st.title("🧑‍💼 OCI GenAI Leave Assistant")
    st.caption("Ask me to check leave balances or apply for leave. Example: 'How many sick leaves do I have left?' or 'Apply 2 days of annual leave starting tomorrow.'")

    ensure_backend_running()
    init_state()

    # Sidebar config
    with st.sidebar:
        st.header("Settings")
        profile = st.text_input("OCI Config Profile", value=os.getenv("OCI_PROFILE", "DEFAULT"))
        region = st.text_input("OCI Region", value=os.getenv("OCI_REGION", ""))
        compartment = st.text_input("Compartment OCID", value=os.getenv("GENAI_COMPARTMENT_OCID", ""))
        model_id = st.text_input("Model ID", value=os.getenv("GENAI_MODEL_ID", "meta.llama-3.1-8b-instruct"))
        st.markdown("<small>Uses /home/opc/.oci/config by default.</small>", unsafe_allow_html=True)

    client = OciGenAIClient(profile=profile or None, region=region or None, compartment_id=compartment or None, model_id=model_id or None)
    orchestrator = LeaveOrchestrator(BACKEND_URL, client)

    # Chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input
    prompt = st.chat_input("Type your request...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Process
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    result = orchestrator.handle(prompt)
                    st.session_state.messages.append({"role": result.role, "content": result.content})
                    st.markdown(result.content)
                    with st.expander("Details"):
                        st.json(result.payload)
                except Exception as e:
                    err = f"Error: {e}"
                    st.session_state.messages.append({"role": "assistant", "content": err})
                    st.error(err)


if __name__ == "__main__":
    main()
