# import streamlit as st
# import pandas as pd
# import requests
# import json

# # --- CONFIG ---
# API_URL = "http://localhost:8000/enrich"
# st.set_page_config(page_title="Alumni Enrichment", layout="wide")

# st.title("🎓 Alumni Data Enrichment (Grok + Apify)")
# st.markdown("Upload a CSV to fetch live data using **Grok (Logic)** and **Apify (Live Verification)**.")

# # --- SIDEBAR ---
# with st.sidebar:
#     uploaded_file = st.file_uploader("Upload Alumni CSV", type=["csv"])
#     enrich_btn = st.button("🚀 Enrich Profiles", type="primary", disabled=not uploaded_file)

# # --- HELPER: CARD RENDERER ---
# def render_provider_results(name, results_list):
#     """Renders all data cards for a single provider."""
#     if not results_list or not isinstance(results_list, list):
#         st.warning(f"{name}: No data")
#         return

#     st.markdown(f"### {name} ({len(results_list)} matches)")
    
#     for idx, data in enumerate(results_list):
#         status_color = "✅" if data.get("status") != "error" else "❌"
        
#         with st.container(border=True):
#             st.markdown(f"**Match #{idx + 1} {status_color}**")
            
#             if data.get("status") == "error":
#                 st.error(data.get("message", "Unknown error"))
#             else:
#                 st.markdown(f"**Role:** {data.get('role', 'N/A')}")
#                 st.markdown(f"**Company:** {data.get('company', 'N/A')}")
#                 st.markdown(f"**Location:** {data.get('location', 'N/A')}")
                
#                 linkedin = data.get('linkedin', 'N/A')
#                 if linkedin and linkedin != "N/A":
#                     st.markdown(f"[LinkedIn Profile]({linkedin})")
#                 else:
#                     st.caption("No LinkedIn URL")
                
#                 with st.expander("Tech Stack & Summary"):
#                     st.caption(f"**Stack:** {data.get('tech_stack', 'N/A')}")
#                     st.caption(f"**Summary:** {data.get('summary', 'N/A')[:150]}...")

# # --- MAIN APP LOGIC ---
# if enrich_btn and uploaded_file:
#     with st.spinner("Enriching profiles via Grok and Apify..."):
#         try:
#             # FIX: Send filename and MIME type explicitly
#             files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")}
            
#             response = requests.post(API_URL, files=files)
            
#             if response.status_code == 200:
#                 results = response.json()
#                 st.success(f"Processed {len(results)} profiles!")
                
#                 # Render Results
#                 for alumni in results:
#                     meta = alumni.get('meta', {})
#                     enrichment = alumni.get('enrichment', {})
                    
#                     st.divider()
#                     st.subheader(f"👤 {meta.get('name', 'Unknown')} (Class of {meta.get('grad_year', 'N/A')})")
#                     st.caption(f"Original Record: {meta.get('original_company', 'N/A')} | ID: {meta.get('id', 'N/A')}")
                    
#                     # 2 Columns for the Focused Stack
#                     col1, col2 = st.columns(2)
                    
#                     with col1:
#                         render_provider_results("🧠 Grok AI (Logic)", enrichment.get('Grok', []))
#                     with col2:
#                         render_provider_results("🕷️ Apify (Live)", enrichment.get('Apify', []))

#                     with st.expander("View Raw JSON"):
#                         st.json(alumni)
            
#             else:
#                 st.error(f"Server Error: {response.status_code}")
#                 try:
#                     st.json(response.json())
#                 except:
#                     st.write(response.text)
                
#         except Exception as e:
#             st.error(f"Connection Error: {e}")




import streamlit as st
import pandas as pd
import requests
import json

# --- CONFIG ---
API_URL = "http://localhost:8000/enrich"
TEST_URL = "http://localhost:8000/test-connections"

st.set_page_config(page_title="Alumni Enrichment", layout="wide")

st.title("🎓 Alumni Data Enrichment (Grok + Apify)")
st.markdown("Upload a CSV for bulk processing OR use the sidebar for a quick manual lookup.")

# --- HELPER FUNCTIONS ---

def render_provider_results(name, results_list):
    """Renders all data cards for a single provider."""
    # Handle single dict result (from manual lookup) vs list (from bulk)
    if isinstance(results_list, dict):
        results_list = [results_list]
        
    if not results_list or not isinstance(results_list, list):
        st.warning(f"{name}: No data found")
        return

    st.markdown(f"### {name}")
    
    for idx, data in enumerate(results_list):
        # Determine status (Success/Error)
        is_error = data.get("status") == "error" or "error" in data
        status_icon = "❌" if is_error else "✅"
        
        with st.container(border=True):
            st.markdown(f"**Result #{idx + 1} {status_icon}**")
            
            if is_error:
                error_msg = data.get("message") or data.get("error") or "Unknown error"
                st.error(f"Error: {error_msg}")
            else:
                # Display success data
                # Handle different field names between Apify/Grok if necessary
                full_name = data.get('full_name') or data.get('title') or 'N/A'
                role = data.get('role') or data.get('subTitle') or 'N/A'
                
                st.markdown(f"**Name:** {full_name}")
                st.markdown(f"**Role:** {role}")
                st.markdown(f"**Company:** {data.get('company', 'N/A')}")
                st.markdown(f"**Location:** {data.get('location', 'N/A')}")
                
                linkedin = data.get('linkedin', 'N/A')
                if linkedin and linkedin != "N/A":
                    st.markdown(f"[LinkedIn Profile]({linkedin})")
                
                # Tech Stack & Summary
                stack = data.get('stack') or data.get('tech_stack', [])
                if stack:
                    st.caption(f"**Stack:** {', '.join(stack) if isinstance(stack, list) else stack}")
                
                summary = data.get('summary', '')
                if summary:
                    with st.expander("Read Summary"):
                        st.write(summary)

def enrich_single_profile(row_data):
    """Helper to send a single manual request to the backend."""
    try:
        with st.spinner(f"Searching for {row_data['First_Name']}..."):
            response = requests.post(TEST_URL, json=row_data, timeout=60)
            
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"Server Error: {response.status_code}"}
    except Exception as e:
        return {"error": f"Connection Error: {str(e)}"}

# --- SIDEBAR ---
with st.sidebar:
    st.header("📂 Bulk Upload")
    uploaded_file = st.file_uploader("Upload Alumni CSV", type=["csv"])
    enrich_btn = st.button("🚀 Enrich CSV", type="primary", disabled=not uploaded_file)
    
    st.markdown("---")
    
    st.header("🔍 Manual Lookup")
    with st.form("manual_lookup_form"):
        st.write("Check a single profile instantly:")
        f_name = st.text_input("First Name", placeholder="e.g. Satya")
        l_name = st.text_input("Last Name", placeholder="e.g. Nadella")
        company = st.text_input("Company", placeholder="e.g. Microsoft")
        degree = st.text_input("Degree (Optional)", placeholder="e.g. MBA")
        
        manual_submit = st.form_submit_button("Enrich Person")

# --- MAIN APP LOGIC ---

# 1. MANUAL LOOKUP LOGIC
if manual_submit:
    if not f_name or not l_name:
        st.error("⚠️ Please enter at least a First Name and Last Name.")
    else:
        st.subheader(f"🔎 Results for: {f_name} {l_name}")
        
        # Prepare data
        manual_row = {
            "First_Name": f_name,
            "Last_Name": l_name,
            "Company": company,
            "Degree": degree,
            "Original_Name": f"{f_name} {l_name}"
        }
        
        # Call Backend
        results = enrich_single_profile(manual_row)
        
        if "error" in results:
            st.error(results["error"])
        else:
            # Display Columns
            col1, col2 = st.columns(2)
            
            # Grok Results
            with col1:
                grok_data = results.get("grok", {})
                # Extract the inner 'data' list or dict
                inner_data = grok_data.get("data", [])
                # Sometimes the API returns {records: [...]}, handle that
                if isinstance(inner_data, dict) and "records" in inner_data:
                    inner_data = inner_data["records"]
                
                render_provider_results("🧠 Grok AI (Logic)", inner_data)

            # Apify Results
            with col2:
                apify_data = results.get("apify", {})
                inner_data = apify_data.get("data", [])
                render_provider_results("🕷️ Apify (Live)", inner_data)
                
            with st.expander("View Raw JSON Response"):
                st.json(results)

# 2. BULK CSV LOGIC
elif enrich_btn and uploaded_file:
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
                        # Extract Grok records safely
                        grok_raw = enrichment.get('Grok', {})
                        # If Grok returns a dict with 'records', use that list
                        if isinstance(grok_raw, dict) and "records" in grok_raw:
                            grok_list = grok_raw["records"]
                        elif isinstance(grok_raw, list):
                            grok_list = grok_raw
                        else:
                            grok_list = [grok_raw] if grok_raw else []
                            
                        render_provider_results("🧠 Grok AI (Logic)", grok_list)

                    with col2:
                        # Extract Apify records safely
                        apify_raw = enrichment.get('Apify', [])
                        # Apify usually returns a list directly, but let's be safe
                        apify_list = apify_raw if isinstance(apify_raw, list) else [apify_raw]
                        
                        render_provider_results("🕷️ Apify (Live)", apify_list)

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

# Default State (Instructions)
elif not manual_submit and not enrich_btn:
    st.info("👈 Use the sidebar to **Upload a CSV** or **Manually Lookup** a profile.")



