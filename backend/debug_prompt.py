from core.prompt_loader import get_global_system_context

context = get_global_system_context()
print(f"Length in chars: {len(context)}")
print(f"Approx tokens (char/4): {len(context)/4}")
print(f"Word count: {len(context.split())}")
print("--- LAST 100 CHARS ---")
print(context[-100:])
