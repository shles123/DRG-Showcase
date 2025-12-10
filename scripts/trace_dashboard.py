import streamlit as st
import json
import os
import glob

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

    # Metrics Summary
    total_tokens = sum([l.get('metrics', {}).get('total_tokens', 0) for l in logs])
    total_calls = len(logs)
    
    # Calculate total duration (if latency exists)
    total_latency = sum([l.get('latency_sec', 0) for l in logs])
    
    # Display Top Metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("LLM Calls", total_calls)
    c2.metric("Total Tokens", f"{total_tokens:,}")
    c3.metric("Avg Latency", f"{total_latency/total_calls:.2f}s" if total_calls else "0s")
    c4.metric("Est. Cost", f"${(total_tokens / 1000) * 0.01:.4f}") # Rough estimate ($0.01/1k)

    st.divider()

    # Filter by Node
    all_nodes = list(set([l.get('node', 'Unknown') for l in logs]))
    selected_node = st.sidebar.multiselect("Filter by Node", all_nodes, default=all_nodes)
    
    filtered_logs = [l for l in logs if l.get('node') in selected_node]

    # Render List
    for entry in filtered_logs:
        # Extract data safely
        node = entry.get('node', 'unknown')
        subskill = entry.get('subskill', '')
        time_str = format_timestamp(entry.get('timestamp', ''))
        metrics = entry.get('metrics', {})
        interaction = entry.get('interaction', {})
        
        # Color coding for badge
        badge_color = "blue" if node == "planner" else "orange" if node == "executor" else "green"
        
        # Row Header
        header = f"**{time_str}** | :{badge_color}[{node.upper()}] {subskill} | ⚡ {metrics.get('total_tokens', 0)} toks | ⏱️ {entry.get('latency_sec', 0)}s"
        
        with st.expander(header):
            # Metadata Grid
            mc1, mc2, mc3 = st.columns(3)
            mc1.caption(f"**Model:** {entry.get('model')}")
            mc2.caption(f"**Finish Reason:** {entry.get('finish_reason')}")
            mc3.caption(f"**Cache Hits:** {metrics.get('cache_hits', 0)}")

            # Interaction
            st.markdown("#### 📥 Input")
            st.info(interaction.get('input', 'No input logged'))
            
            st.markdown("#### 📤 Output")
            st.success(interaction.get('output', 'No output logged'))
            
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