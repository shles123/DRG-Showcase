import streamlit as st
import json
import os
import glob
from datetime import datetime

# --- CONFIGURATION ---
st.set_page_config(page_title="DRG Flight Recorder", layout="wide", page_icon="✈️")
LOG_DIR = "logs"

# --- HELPER FUNCTIONS ---
def load_jsonl(filepath):
    data = []
    try:
        with open(filepath, 'r') as f:
            for line in f:
                try:
                    data.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        st.error(f"Error reading file: {e}")
    return data[::-1] # Newest first

def load_json(filepath):
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        st.error(f"Error reading crash report: {e}")
        return {}

def format_timestamp(iso_str):
    try:
        return iso_str.split("T")[1][:8] # HH:MM:SS
    except:
        return iso_str

# --- SIDEBAR: FILE SELECTOR ---
st.sidebar.title("🎛️ Flight Control")

# Get all log files (both traces and crashes)
files = glob.glob(os.path.join(LOG_DIR, "*"))
# Filter for .jsonl (traces) and .json (crashes)
files = [f for f in files if f.endswith(".jsonl") or f.endswith(".json")]

if not files:
    st.sidebar.warning("No logs found in logs/ directory.")
    st.stop()

# Sort files by creation time (Newest on top)
files.sort(key=os.path.getmtime, reverse=True)
filenames = [os.path.basename(f) for f in files]

selected_filename = st.sidebar.selectbox("Select Record", filenames)
selected_filepath = os.path.join(LOG_DIR, selected_filename)

# --- MAIN LOGIC ---
if "crash_" in selected_filename:
    # === CRASH REPORT VIEW ===
    st.title("💥 Crash Report Analysis")
    st.markdown(f"`{selected_filename}`")
    
    report = load_json(selected_filepath)
    
    if report:
        st.error(f"**Error Message:** {report.get('error_message', 'Unknown Error')}")
        
        c1, c2 = st.columns(2)
        with c1:
            st.info(f"**Timestamp:** {report.get('timestamp')}")
        with c2:
            st.warning("**Status:** Application Crashed")

        with st.expander("🕵️‍♀️ Traceback (Click to View)", expanded=True):
            st.code(report.get('traceback', 'No traceback found'), language='python')
        
        st.subheader("Last Known State")
        st.json(report.get('last_known_state', {}))

else:
    # === FLIGHT RECORDER VIEW (TRACES) ===
    st.title("✈️ LLM Flight Recorder")
    st.markdown(f"`{selected_filename}`")

    logs = load_jsonl(selected_filepath)
    
    if not logs:
        st.warning("File is empty.")
        st.stop()

    # --- FILTER LOGIC (MOVED UP) ---
    # We filter *before* calculating metrics so the top bar is dynamic
    all_nodes = list(set([l.get('node', 'Unknown') for l in logs]))
    
    # Sidebar Filters
    st.sidebar.divider()
    selected_nodes = st.sidebar.multiselect("Filter by Node", all_nodes, default=all_nodes)
    
    # Apply Filter
    filtered_logs = [l for l in logs if l.get('node') in selected_nodes]

    # --- DYNAMIC METRICS SUMMARY ---
    total_tokens = sum([l.get('metrics', {}).get('total_tokens', 0) for l in filtered_logs])
    total_calls = len(filtered_logs)
    
    # Calculate total duration (if latency exists)
    total_latency = sum([l.get('latency_sec', 0) for l in filtered_logs])
    avg_latency = (total_latency / total_calls) if total_calls > 0 else 0
    
    # Calculate Cache Hits (Sum of all calls)
    total_cached = sum([
        l.get('metrics', {}).get('prompt_tokens_details', {}).get('cached_tokens', 0) 
        for l in filtered_logs
    ])

    # Calculate Total Runtime
    runtime_str = "0.00s"
    if filtered_logs:
        try:
            last_ts = datetime.fromisoformat(filtered_logs[0]['timestamp'])
            first_ts = datetime.fromisoformat(filtered_logs[-1]['timestamp'])
            delta = last_ts - first_ts
            runtime_str = f"{delta.total_seconds():.2f}s"
        except Exception:
            pass

    # Display Top Metrics (Now Dynamic!)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("LLM Calls", total_calls)
    c2.metric("Total Runtime", runtime_str)
    c3.metric("Total Tokens", f"{total_tokens:,}")
    c4.metric("Avg Latency", f"{avg_latency:.2f}s")
    
    # Cost Estimate (very rough: $2.50/1m input, $10/1m output -> avg ~$5/1m -> $0.005/1k)
    # Adjust this multiplier based on your actual model mix (e.g. gpt-4o vs mini)
    est_cost = (total_tokens / 1_000_000) * 5.00 
    c5.metric("Est. Cost", f"${est_cost:.4f}")

    # Extra Row for Cache Stats
    if total_cached > 0:
        st.caption(f"♻️ **Cache Savings:** {total_cached:,} tokens ({(total_cached/total_tokens)*100:.1f}% of total)")

    st.divider()

    # Render List
    for entry in filtered_logs:
        # Extract data safely
        node = entry.get('node', 'unknown')
        subskill = entry.get('subskill', '')
        time_str = format_timestamp(entry.get('timestamp', ''))
        metrics = entry.get('metrics', {})
        interaction = entry.get('interaction', {})
        
        # Extract Cached Tokens for this specific call
        cached = metrics.get('prompt_tokens_details', {}).get('cached_tokens', 0)
        input_toks = metrics.get('input_tokens', 0)
        output_toks = metrics.get('output_tokens', 0)
        total_toks = metrics.get('total_tokens', 0)
        finish_reason = entry.get('finish_reason', 'unknown')
        latency = entry.get('latency_sec', 0)

        # Determine success/failure icon
        if "error" in finish_reason.lower() or metrics == {}:
             status_icon = "🔴"
        else:
             status_icon = "🟢"

        # Color coding for badge
        badge_color = "blue" if node == "planner" else "orange" if node == "executor" else "green"
        
        # Cache Badge Logic
        cache_badge = f" ♻️{cached}" if cached > 0 else ""

        # Create the expander label
        # Row Header
        header = (
            f"{status_icon} **{time_str}** | "
            f":{badge_color}[{node.upper()}] {subskill} | "
            f"⚡ {input_toks} in / {output_toks} out | "
            f"⏱️ {latency}s"
        )
        
        with st.expander(header):
            # Metadata Grid
            mc1, mc2, mc3, mc4 = st.columns(4)
            mc1.caption(f"**Model:** {entry.get('model')}")
            mc2.caption(f"**Finish:** {entry.get('finish_reason')}")
            mc3.caption(f"**Fingerprint:** {entry.get('fingerprint', 'N/A')}")
            
            # Highlight Cache in the details view
            mc4.metric("Cached Tokens", f"{cached}", delta_color="normal" if cached == 0 else "off")

            # Interaction
            if 'input' in interaction:
                st.markdown("#### 📥 Input")
                st.info(interaction['input'])
                
                with st.expander("View Full Raw Content", expanded=False):
                    st.code(interaction['input'], language="markdown")
            
            if 'output' in interaction:
                st.markdown("#### 📤 Output")
                st.success(interaction['output'])
            
            # Raw Data Access
            with st.popover("View Raw JSON"):
                st.json(entry)

# --- SIDEBAR UTILS ---
st.sidebar.divider()
if st.sidebar.button("🗑️ Clear All Logs"):
    for f in glob.glob(os.path.join(LOG_DIR, "*")):
        try:
            os.remove(f)
        except: pass
    st.rerun()