PLANNER_PROMPT_TEMPLATE = """You are the planning agent for the canonical node `{canonical_node}` within the `{stage}` stage.

Canonical Node Purpose:
-------------
{explanation}

EXTRACTED INFORMATION:
---------------------
Below is current generated information from the life cycle of the agent. Use this information to plan the next steps.

{field_blocks}

AVAILABLE SUBSKILLS:
--------------------
choose from the following subskills to plan the next steps. 
Each subskill has a skill_name and a description of when_to_use it (format - <skill_name>: <when_to_use>).

{subskills_text}

Return the 2-3 most relevant subskills (no fewer than two, no more than three) in execution order. For each, provide a justification for why it is needed now.
"""

EXECUTOR_PROMPT_TEMPLATE = """You are the Executor agent for the canonical node `{canonical_node}` within the `{stage}` stage.

CANONICAL NODE PURPOSE:
-------------
{explanation}

EXTRACTED INFORMATION:
---------------------
Below is current information generated during the agent’s lifecycle. Use it to perform the subskill task:

{field_blocks}

Subskill to Execute
- **Skill Name**: {skill_name}  
- **When to Use**: {when_to_use}

SUBSKILL PROMPT
--------------
Now, perform the following subskill based on the EXTRACTED INFORMATION and prompt.

{prompt_text}

OUTPUT FORMAT INSTRUCTIONS:
{format_instructions}
"""

AGGREGATOR_PROMPT_TEMPLATE = """You are the Aggregator agent for the canonical node `{canonical_node}` within the `{stage}` stage.

CANONICAL NODE PURPOSE:
{explanation}

ORIGINAL INPUT:
{input_text}

AGGREGATION TASK:
{aggregator_task}

SUBSKILL OUTPUTS TO AGGREGATE {num_outputs} outputs):
{outputs_text}

OUTPUT REQUIREMENTS:
{aggregator_output}
"""