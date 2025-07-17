# src/prompts/skill_prompt.py
from typing import Any
from .state_types import MainState

def build_skill_prompt(graph: str, canonical_node: str, template: str, state: MainState) -> str:
    """
    Given a prompt template (from your subskill JSON) and the current state,
    return the fully‐filled LLM prompt.

    The template can reference:
      - {input_text}         : the raw social‐media post
      - {context}            : any pre‐existing context you’ve stored
      - any other state fields you choose to expose

    If the template doesn’t contain {input_text}, we append the post
    at the end under “POST:” so you never forget to feed it in.
    """
    variables = {
        "input_text": state.input_text,
        "context": state.context or "",
        # add more if needed, e.g. "cur_canonical_node": state.cur_canonical_node
    }

    try:
        prompt = template.format(**variables)
    except KeyError:
        # your template didn’t include {input_text}, so just tack it on
        prompt = f"{template}\n\nPOST:\n{state.input_text}"

    return prompt
