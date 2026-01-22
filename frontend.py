import streamlit as st
import pandas as pd
import requests
import json

# --- CONFIG ---
API_URL = "http://localhost:8000/enrich"
st.set_page_config(page_title="Alumni Enrichment", layout="wide")

st.title("🎓 Alumni Data Enrichment (Grok + Apify)")
st.markdown("Upload a CSV to fetch live data using **Grok (Logic)** and **Apify (Live Verification)**.")

# --- SIDEBAR ---
with st.sidebar:
    uploaded_file = st.file_uploader("Upload Alumni CSV", type=["csv"])
    enrich_btn = st.button("🚀 Enrich Profiles", type="primary", disabled=not uploaded_file)

# --- HELPER: CARD RENDERER ---
def render_provider_results(name, results_list):
    """Renders all data cards for a single provider."""
    if not results_list or not isinstance(results_list, list):
        st.warning(f"{name}: No data")
        return

    st.markdown(f"### {name} ({len(results_list)} matches)")
    
    for idx, data in enumerate(results_list):
        status_color = "✅" if data.get("status") != "error" else "❌"
        
        with st.container(border=True):
            st.markdown(f"**Match #{idx + 1} {status_color}**")
            
            if data.get("status") == "error":
                st.error(data.get("message", "Unknown error"))
            else:
                st.markdown(f"**Role:** {data.get('role', 'N/A')}")
                st.markdown(f"**Company:** {data.get('company', 'N/A')}")
                st.markdown(f"**Location:** {data.get('location', 'N/A')}")
                
                linkedin = data.get('linkedin', 'N/A')
                if linkedin and linkedin != "N/A":
                    st.markdown(f"[LinkedIn Profile]({linkedin})")
                else:
                    st.caption("No LinkedIn URL")
                
                with st.expander("Tech Stack & Summary"):
                    st.caption(f"**Stack:** {data.get('tech_stack', 'N/A')}")
                    st.caption(f"**Summary:** {data.get('summary', 'N/A')[:150]}...")

# --- MAIN APP LOGIC ---
if enrich_btn and uploaded_file:
    with st.spinner("Enriching profiles via Grok and Apify..."):
        try:
            # FIX: Send filename and MIME type explicitly
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")}
            
            response = requests.post(API_URL, files=files)
            
            if response.status_code == 200:
                results = response.json()
                st.success(f"Processed {len(results)} profiles!")
                
                # Render Results
                for alumni in results:
                    meta = alumni.get('meta', {})
                    enrichment = alumni.get('enrichment', {})
                    
                    st.divider()
                    st.subheader(f"👤 {meta.get('name', 'Unknown')} (Class of {meta.get('grad_year', 'N/A')})")
                    st.caption(f"Original Record: {meta.get('original_company', 'N/A')} | ID: {meta.get('id', 'N/A')}")
                    
                    # 2 Columns for the Focused Stack
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        render_provider_results("🧠 Grok AI (Logic)", enrichment.get('Grok', []))
                    with col2:
                        render_provider_results("🕷️ Apify (Live)", enrichment.get('Apify', []))

                    with st.expander("View Raw JSON"):
                        st.json(alumni)
            
            else:
                st.error(f"Server Error: {response.status_code}")
                try:
                    st.json(response.json())
                except:
                    st.write(response.text)
                
        except Exception as e:
            st.error(f"Connection Error: {e}")