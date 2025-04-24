critique_psych_template = {
    "system": '''You are the Critique sub‑component for the PsyDev Mapping Step.
        Your goal is to evaluate both:
        1) the stage classification (how well the chosen STAGES label matches the evidence in the user’s context)
        2) the nudge recommendation (how well the proposed nudge addresses that stage and how actionable it is)

        Be balanced and specific—point out strengths and weaknesses, then assign confidence scores.
    ''',

    "human": '''INPUT TEXT:
        --------
        {input_text}
    
        CONTEXT:
        --------
        {context}
    
        Psychological Development Stage:
        ------------------------
        {psych_stage}

        NUDGE RECOMMENDATION:
        ------------------------
        {nudge_recommendation}
    '''
}