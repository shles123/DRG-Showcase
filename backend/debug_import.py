import inspect
import sys
import os

# Add src to sys.path explicitly to mimic potential pytest behavior or standard run
sys.path.insert(0, os.path.abspath("src"))

try:
    from graph.nodes.supervisors import crs_supervisor_node
    print(f"File: {inspect.getsourcefile(crs_supervisor_node)}")
    print(f"Signature: {inspect.signature(crs_supervisor_node)}")
except ImportError as e:
    print(f"ImportError: {e}")
except Exception as e:
    print(f"Error: {e}")
