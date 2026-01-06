from pathlib import Path


# --- AI MODEL CONFIGURATION ---
FLASH_2_MODEL = "gemini-2.5-flash"
FLASH_3_MODEL = "gemini-3-flash-preview"
PRO_MODEL = "gemini-3-pro"
FALLBACK_MODEL = "gpt-4o"


# --- LLM PARAMETERS & TUNING ---
DEFAULT_TEMPERATURE = 1.0
DEFAULT_MAX_RETRIES = 0
DEFAULT_CRITIQUE_THRESHOLD = 0.65

# gemini 2.5 models
THINKING_BUDGET = 0

# gemini 3 models
FLASH_THINKING_LEVEL = "minimal"   # options: "minimal", low", "medium", "high"
PRO_THINKING_LEVEL = "high"    # options: "low", "high"

# --- AGENT & NODE LIMITS ---

# --- Research Agent Limits ---
RESEARCH_MAX_TOOL_CALLS = 1
TOOL_LIMIT_WARNING = "You have reached your tool limit. Please stop and submit your final report."

# --- Executor Node Limits ---
EXECUTOR_MAX_TOOL_CALLS = 2

# --- Planner Node Logic ---
PLANNER_MIN_SUBSKILLS = 2
PLANNER_MAX_SUBSKILLS = 3


# --- Tavily Search Configuration ---
TAVILY_SEARCH_DEPTH = "advanced"
TAVILY_MAX_RESULTS = 3


# --- FILE PATHS ---

# --- Base directory for templates (assumes running from project root) ---
TEMPLATE_DIR = Path("templates")

PLANNER_TEMPLATE_PATH = TEMPLATE_DIR / "planner_template.md"
EXECUTOR_TEMPLATE_PATH = TEMPLATE_DIR / "executor_template.md"
AGGREGATOR_TEMPLATE_PATH = TEMPLATE_DIR / "aggregator_template.md"
GLOBAL_SYSTEM_PROMPT_PATH = TEMPLATE_DIR / "global_system.md"

# --- List of nodes that perform critique functions ---
CRITIQUE_NODE_NAMES = [
    "ctx_critique", 
    "psy_critique", 
    "draft_critique"
]