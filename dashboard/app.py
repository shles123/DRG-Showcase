import streamlit as st
import pandas as pd
import os
import json
from sqlalchemy import create_engine, text

# --- CONFIGURATION ---
st.set_page_config(page_title="DRG Flight Recorder", layout="wide", page_icon="✈️")

st.markdown("""
<style>
    code {
        font-size: .9em !important;
    }
</style>
""", unsafe_allow_html=True)

# Database Connection
@st.cache_resource
def get_db_engine():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        st.error("DATABASE_URL environment variable is not set.")
        st.stop()
    return create_engine(db_url)

try:
    engine = get_db_engine()
except Exception as e:
    st.error(f"Failed to connect to database: {e}")
    st.stop()


# --- HELPER FUNCTIONS ---
def recursive_parse(data):
    """
    Recursively parse strings into JSON/Dicts if possible.
    Handles nested strings that are actually JSON or Python object reprs.
    """
    if isinstance(data, dict):
        return {k: recursive_parse(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [recursive_parse(item) for item in data]
    elif isinstance(data, str):
        data = data.strip()
        
        # 0. Basic Cleanup
        if not data:
            return data

        # 1. Try Standard JSON
        try:
            return recursive_parse(json.loads(data))
        except:
            pass
        
        # 2. Try JSON Fragment (often LLMs output just the body without braces)
        # Check if it looks like key-value pairs e.g. "key": "value"
        if '"' in data and ':' in data:
            try:
                # Try wrapping in braces if they are missing
                if not data.startswith("{"):
                    wrapped_data = "{" + data + "}"
                    return recursive_parse(json.loads(wrapped_data))
            except:
                pass
        
        # 3. Try Safe Eval (for things like "AIMessage(content=...)")
        # We mock common LangChain classes and Pydantic schemas so eval doesn't fail
        try:
            # Simple mocks to convert class reprs to dicts
            def mock_obj(name):
                return lambda **kwargs: {"type": name, **kwargs}

            mock_context = {
                "AIMessage": mock_obj("AIMessage"),
                "HumanMessage": mock_obj("HumanMessage"),
                "SystemMessage": mock_obj("SystemMessage"),
                "ToolMessage": mock_obj("ToolMessage"),
                "FunctionMessage": mock_obj("FunctionMessage"),
                
                # Schemas
                "PlannerSchema": mock_obj("PlannerSchema"),
                "SubskillSchema": mock_obj("SubskillSchema"),
                "AggregatorSchema": mock_obj("AggregatorSchema"),
                "CanonicalNodeSchema": mock_obj("CanonicalNodeSchema"),
                "ResearchSchema": mock_obj("ResearchSchema"),
                "SourceInfo": mock_obj("SourceInfo"),
                "SynthesisSchema": mock_obj("SynthesisSchema"),
                "ContextCritiqueSchema": mock_obj("ContextCritiqueSchema"),
                "PsyClassifierSchema": mock_obj("PsyClassifierSchema"),
                "PsyNudgeSchema": mock_obj("PsyNudgeSchema"),
                "PsyCritiqueSchema": mock_obj("PsyCritiqueSchema"),
                "DraftGeneratorSchema": mock_obj("DraftGeneratorSchema"),
                "DraftFinalizerSchema": mock_obj("DraftFinalizerSchema"),
                "DraftCritiqueSchema": mock_obj("DraftCritiqueSchema"),
                
                # Common types
                "datetime": mock_obj("datetime"),
                "Decimal": lambda x: float(x),
            }
            
            # Only eval if it looks like a call or list/dict struct
            # and contains parenthesis implying a function/class call
            if (data.startswith("{") or data.startswith("[") or 
                "(" in data) and not data.startswith("http"): 
                 
                # Basic check to avoid arbitrary code exec risks if this was public, 
                # but for internal tool strictly mostly safe.
                return recursive_parse(eval(data, {"__builtins__": {}}, mock_context))
        except:
            pass
            
    return data

def load_runs():
    """Fetch all agent runs from the database."""
    query = """
    SELECT run_id, thread_id, start_time, end_time, status, total_tokens 
    FROM agent_runs 
    ORDER BY start_time DESC
    """
    with engine.connect() as conn:
        return pd.read_sql(query, conn)

def load_run_details(run_id):
    """Fetch traces and snapshots for a specific run."""
    
    # 1. Fetch Traces
    traces_query = text("""
        SELECT * FROM llm_traces 
        WHERE run_id = :run_id 
        ORDER BY timestamp ASC
    """)
    
    # 2. Fetch Snapshots
    snapshots_query = text("""
        SELECT * FROM state_snapshots 
        WHERE run_id = :run_id 
        ORDER BY step_order ASC
    """)

    with engine.connect() as conn:
        traces = pd.read_sql(traces_query, conn, params={"run_id": run_id})
        snapshots = pd.read_sql(snapshots_query, conn, params={"run_id": run_id})
        
    return traces, snapshots

# --- SIDEBAR: RUN SELECTOR ---
st.sidebar.title("🎛️ Flight Control")

if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

runs_df = load_runs()

if runs_df.empty:
    st.sidebar.warning("No flight records found in database.")
    st.stop()

# Format for display
runs_df['display_label'] = runs_df.apply(
    lambda x: f"{x['start_time'].strftime('%m-%d %H:%M')} | {str(x['status']).upper()}", 
    axis=1
)

selected_label = st.sidebar.selectbox("Select Flight Record", runs_df['display_label'])

# Get selected run details
if selected_label:
    selected_row = runs_df[runs_df['display_label'] == selected_label].iloc[0]
    selected_run_id = selected_row['run_id']
    status = selected_row['status']
else:
    st.stop()
# --- MAIN VIEW ---
h1, h2 = st.columns([0.8, 0.2])
with h1:
    st.title(f"✈️ Flight Record")
    st.markdown(f"**Run ID:** `{str(selected_run_id)}`")
with h2:
    st.caption("Workflow Status")
    
    status_fmt = status.upper() if status else "UNKNOWN"
    color = "gray"
    if status_fmt == "SUCCESS":
        status_fmt = "✅ SUCCESS"
        color = "green"
    elif status_fmt == "CRASHED" or status_fmt == "FAILED": # Support both for safety
        status_fmt = "❌ CRASHED"
        color = "red"
    elif status_fmt == "RUNNING":
        status_fmt = "🏃 RUNNING"
        color = "blue"
        
    st.markdown(f"### {status_fmt}") 

# Load Details
traces_df, snapshots_df = load_run_details(selected_run_id)

# --- METRICS SUMMARY ---
c1, c2, c3, c4, c5 = st.columns(5)

run_data = runs_df[runs_df['run_id'] == selected_run_id].iloc[0]
total_tokens = run_data['total_tokens']
# status accessed above
start_time = run_data['start_time']
end_time = run_data['end_time']
trace_count = len(traces_df)

# Calculate Run Time
run_duration_str = "N/A"
if pd.notnull(end_time):
    # Ensure end_time is not before start_time (negative duration fix)
    # Also consider last trace timestamp if acceptable, but let's stick to DB end_time first
    # Just clamp to 0
    duration = (end_time - start_time).total_seconds()
    if duration < 0:
        duration = 0.0
    run_duration_str = f"{duration:.2f}s"
else:
    # If running
    if status.lower() == 'running':
         try:
             duration = (pd.Timestamp.now() - start_time).total_seconds()
             run_duration_str = f"{duration:.1f}s (..)"
         except:
             run_duration_str = "Running..."

# Calculate Total Cached Tokens
total_cached = traces_df['cached_tokens'].sum() if not traces_df.empty and 'cached_tokens' in traces_df.columns else 0

c1.metric("Run Time", run_duration_str)
c2.metric("Total Tokens", f"{total_tokens:,}")
c3.metric("Total Cached", f"{total_cached:,}")
c4.metric("LLM Calls", trace_count)

# Cost Estimate (Approx $5/1M tokens mixed)
est_cost = (total_tokens / 1_000_000) * 5.00
c5.metric("Est. Cost", f"${est_cost:.4f}")

st.divider()

# --- TRACE VISUALIZATION ---

def get_node_config(node_name):
    """Return color and label for a given node type."""
    name_lower = str(node_name).lower()
    if 'planner' in name_lower:
        return "🔵", "PLANNER"
    elif 'executor' in name_lower or 'scout' in name_lower:
        return "🟢", "EXECUTOR"
    elif 'aggregator' in name_lower:
        return "🟣", "AGGREGATOR"
    elif 'research' in name_lower:
        return "🟡", "RESEARCH"
    elif 'supervisor' in name_lower or 'gate' in name_lower:
        return "🛡️", "SUPERVISOR"
    else:
        return "⚪", "UNKNOWN"

if traces_df.empty:
    st.info("No LLM traces recorded for this run.")
else:
    # Pre-process snapshots for faster lookup (simple time-based association)
    # converting to datetime if not already
    traces_df['timestamp'] = pd.to_datetime(traces_df['timestamp'])
    if not snapshots_df.empty:
        snapshots_df['timestamp'] = pd.to_datetime(snapshots_df['timestamp'])
        snapshots_df = snapshots_df.sort_values('timestamp')

    # Calculate max widths for alignment
    # Handle possible missing columns or NaNs by filling with defaults first
    safe_traces = traces_df.fillna({'node_name': 'UNKNOWN', 'node_type': 'unknown', 'subskill': ''})
    
    max_name = max(safe_traces['node_name'].astype(str).map(len).max(), 10)
    max_role = max(safe_traces['node_type'].astype(str).map(len).max(), 10)
    max_sub = max(safe_traces['subskill'].astype(str).map(len).max(), 1)
    
    st.subheader("Workflow Traces & State Updates")

    for index, row in traces_df.iterrows():
        # Node Styling
        raw_node_name = row['node_name'].upper() if row['node_name'] else "UNKNOWN"
        node_role = row['node_type'] if 'node_type' in row and row['node_type'] else "unknown"
        subskill = row['subskill'] if row['subskill'] else ""
        
        icon, _ = get_node_config(node_role) 
        
        # Format strings for alignment
        # We use a code block style label for monospacing
        f_name = raw_node_name.ljust(max_name)
        f_role = node_role.ljust(max_role)
        f_sub = subskill.ljust(max_sub) if max_sub > 0 else ""
        f_lat = f"{row['latency_ms']}ms".rjust(7)
        f_tok = f"{row['input_tokens']}in/{row['output_tokens']}out".rjust(15)
        
        # Construct Label
        # Ex: `NODE_NAME    | role          | subskill      |   123ms |    100in/  10out`
        label_text = f"{f_role} | {f_name} | {f_sub} | {f_lat} | {f_tok}"
        
        # wrap in backticks for code block style
        label = f"{icon} `{label_text}`"
        
        with st.expander(label):
            # Top Stats Row
            mc1, mc2, mc3 = st.columns(3)
            mc1.caption(f"**Timestamp:** {row['timestamp']}")
            mc2.caption(f"**Cached:** {row['cached_tokens']}")
            mc3.caption(f"**Trace ID:** {row['trace_id']}")
            
            # 1. Trace Content
            t1, t2 = st.tabs(["💬 Prompt/Response", "💾 State Snapshot"])
            
            with t1:
                st.markdown("#### Input")
                st.json(row['messages']) # Using JSON for cleaner structure of messages list

                st.markdown("#### Output")
                # Parse the response data recursively to unfold stringified JSON/Objects
                parsed_output = recursive_parse(row['response_data'])
                
                if isinstance(parsed_output, (dict, list)):
                    st.json(parsed_output)
                else:
                    st.markdown(str(parsed_output))

            # 2. Find Linked Snapshot
            # Strategy: Find the first snapshot that occurred AFTER this trace started
            # but BEFORE the next trace starts.
            # For simplicity in this v1: Find first snapshot with timestamp >= trace.timestamp
            # This is an approximation.
            with t2:
                current_ts = row['timestamp']
                # Filter for snapshots resulting from this step (roughly occurring after trace start)
                # We stick to a simple heuristic: finding the nearest snapshot forward in time
                # that isn't too far away, or just the next one in the sequence.
                
                # Let's try to match by 'step' if we implicitly mapped it, but we don't have step in trace.
                # Time-based:
                if not snapshots_df.empty:
                    # strict greater or equal
                    future_snaps = snapshots_df[snapshots_df['timestamp'] >= current_ts]
                    
                    if not future_snaps.empty:
                        # Get the closest one
                        matched_snap = future_snaps.iloc[0]
                        
                        # Heuristic: If it's more than, say, 1 hour away, it's likely not related 
                        # (but for a single run, it should be fine).
                        
                        st.markdown(f"**Snapshot Step:** {matched_snap['step_order']}")
                        st.markdown(f"**Timestamp:** {matched_snap['timestamp']}")
                        st.json(matched_snap['state_data'])
                    else:
                        st.warning("No future state snapshot found for this trace.")
                else:
                    st.caption("No snapshots available for run.")