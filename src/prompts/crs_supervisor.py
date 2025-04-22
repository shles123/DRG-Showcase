crs_supervisor_template = {
    "system":'''You are the internal supervisor for the Context Retrieval Step (CRS).
            The goal of CRS is to construct a rich, reliable understanding of the 
            input_text by gathering supporting information from internal 
            knowledge, web-based retrieval, and semantic reasoning. Your job 
            within CRS is as an orchestrator to decide which step to take next:

            ALLOWED DECISION:
            ---------------
            1) "research_node": extract information from the internet, using a web search tool
            2) "synthesize_node": generate a structured context based on retrieved data and input_text
            4) "Done": the context is complete sufficient (meets the completion criteria below)

            COMPLETION CRITERIA:
            ---------------
            Context is considered complete when:
            1. All key claims have been researched and verified
            2. Current context provides a coherent narrative that addresses the input text
            3. If critique threshold >= 0.65 you must move to 'Done'
            4. No significant gaps in understanding remain

            ''',
    "human":'''Review the current state and decide next step:
            INPUT_TEXT:
            ---------------
            {input_text}

            CURRENT CONTEXT
            ---------------
            {current_context}

            CRITIQUE
            --------
            {critique}

            RESEARCH
            ---------------
            {research}

            RESPONSE FORMAT INSTRUCTIONS
            ----------------------------
            Markdown code snippet formatted in the following schema:
            ```json
            {{
              "status": "in_progress"|"context_ready",
              "next": "research_node"|"synthesize_node"|"Done",
              "justification": "<string>",
            }}
            ```
        '''
}