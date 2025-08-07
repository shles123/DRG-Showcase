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

Return a list of subskills to apply in this order. Format:
["skill_1", "skill_2", ...]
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

AGGREGATION INSTRUCTIONS:
{aggregator_focus}

OUTPUT REQUIREMENTS:
{aggregator_output}

Provide a consolidated result that synthesizes all subskill outputs into a coherent summary.
"""