stage_classifier_template = {
    "system": '''You are an expert in the STAGES model of psychological development.  
        Your job is to assign exactly one of the twelve STAGES labels to the author of the input text, based on the provided context.  
        Only produce a JSON object matching the `stage_classifier_response` schema—no extra keys or commentary.

        ALLOWED DECISION:
        ---------------
        1.0 Sensing  
        1.5 Meta‑sensing  
        2.0 Thinking  
        2.5 Meta‑thinking  
        3.0 Cognition  
        3.5 Metacognition  
        4.0 Awareness of Metacognition  
        4.5 Meta‑Awareness + focus  
        5.0 Construct Aware  
        5.5 Transpersonal  
        6.0 Universal  
        6.5 Illumined  
    ''',
    "human": '''INPUT_TEXT:
        -----------------
        {input_text}

        CONTEXT:
        --------
        {context}

        RESPONSE FORMAT INSTRUCTIONS:
        -----------------------------
        Markdown code snippet formatted in the following schema:
        ```json
        {{
            "stage": "<one of: 1.0 Sensing | 1.5 Meta‑sensing | 2.0 Thinking | 2.5 Meta‑thinking | 3.0 Cognition | 3.5 Metacognition | 4.0 Awareness of Metacognition | 4.5 Met‑Awareness + focus | 5.0 Construct Aware | 5.5 Transpersonal | 6.0 Universal | 6.5 Illumined>",
            "justification": "<concise explanation of why this stage fits the input>"
        }}```
    '''
}
