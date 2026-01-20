import streamlit as st
import pandas as pd
import requests
import json

# --- CONFIG ---
API_URL = "http://localhost:8000/enrich"
st.set_page_config(page_title="Alumni Enrichment", layout="wide")

st.title("🎓 Alumni Data Enrichment")
st.markdown("Upload a CSV to fetch live data from **Grok**, **PDL**, and **Apollo**.")

# --- SIDEBAR ---
with st.sidebar:
    uploaded_file = st.file_uploader("Upload Alumni CSV", type=["csv"])
    enrich_btn = st.button("🚀 Enrich Profiles", type="primary", disabled=not uploaded_file)

# --- HELPER: CARD RENDERER ---
def render_provider_results(name, results_list):
    """Renders all data cards for a single provider."""
    st.markdown(f"### {name} ({len(results_list)} matches)")
    
    for idx, data in enumerate(results_list):
        status_color = "✅" if data.get("status") == "success" else "❌"
        
        with st.container(border=True):
            st.markdown(f"**Match #{idx + 1} {status_color}**")
            if data.get("status") == "success":
                st.markdown(f"**Role:** {data.get('role')}")
                st.markdown(f"**Company:** {data.get('company')}")
                st.markdown(f"**Location:** {data.get('location')}")
                
                if data.get('linkedin') != "N/A":
                    st.markdown(f"[LinkedIn Profile]({data.get('linkedin')})")
                
                with st.expander("Tech Stack & Summary"):
                    st.caption(f"**Stack:** {data.get('tech_stack')}")
                    st.write(data.get('summary'))
            else:
                st.error(f"Error: {data.get('message')}")

# --- MAIN LOGIC ---
if enrich_btn and uploaded_file:
    with st.spinner("⏳ Fetching data from multiple providers..."):
        try:
            # 1. Send Request
            uploaded_file.seek(0)
            files = {"file": (uploaded_file.name, uploaded_file, "text/csv")}
            response = requests.post(API_URL, files=files)
            
            if response.status_code == 200:
                results = response.json()
                st.success(f"Processed {len(results)} profiles!")
                
                # 2. Render Results
                for alumni in results:
                    meta = alumni['meta']
                    enrichment = alumni['enrichment']
                    
                    st.divider()
                    st.subheader(f"👤 {meta['name']} (Class of {meta['grad_year']})")
                    st.caption(f"Original Record: {meta['original_company']} | ID: {meta['id']}")
                    
                    # Create 3 Columns for the providers
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        render_provider_results("Grok AI", enrichment['Grok'])
                    with col2:
                        render_provider_results("PeopleDataLabs", enrichment['PeopleDataLabs'])
                    with col3:
                        render_provider_results("Apollo", enrichment['Apollo'])

                    # Allow raw JSON inspection for debugging
                    with st.expander("View Raw JSON"):
                        st.json(alumni)
            
            else:
                st.error(f"Server Error: {response.status_code}")
                st.write(response.text)
                
        except Exception as e:
            st.error(f"Connection Error: {e}")