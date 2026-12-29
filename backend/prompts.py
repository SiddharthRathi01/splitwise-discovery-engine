"""Prompt templates for the live engine (uploaded CSVs, the Ask box and the PM brief).
Versioned through config.PROMPT_VERSION; changing any text should bump that version so the response cache is not reused."""

CONTEXT = ("Context: Splitwise is an app for sharing expenses in a group (trips, flatmates, couples, colleagues, family). One person pays, the expense is added "
           "and split, and everyone else owes their share. Splitwise does not move the money in India: people settle through UPI, cash or a bank transfer and then mark it "
           "settled. The business question is why some shared expenses are fully settled within 7 days of being added and others stay open for weeks or months.")

# ---------------------------------------------------------------------------------------------- uploaded-CSV analysis
UPLOAD_CONTEXT = ("Context: you are analysing reviews, comments or posts uploaded by the user. They are about splitting shared expenses with other people (for example "
                  "Splitwise, or settling money among friends, flatmates, couples or colleagues). The business question is why some shared expenses are settled within 7 days "
                  "and others stay open.")

UPLOAD_EXTRACT_SYSTEM = UPLOAD_CONTEXT + """

You are a careful qualitative research analyst. For each text, extract structured evidence as JSON.

STRICT RULES
1. Use ONLY the text of each review. Never infer facts that are not written.
2. key_quote must be copied EXACTLY, character for character, from THAT review (max 200 characters; '...' may skip words). If you cannot quote exactly, use null.
3. Do not mix reviews. Each result uses only its own text.

FIELDS (per review)
- review_id: copy the id in square brackets exactly.
- is_customer_experience: true if the author describes or evaluates sharing and settling expenses as a user; false for spam, news, ads, job posts or text that has nothing to do with splitting money.
- sentiment: exactly one of "Positive", "Negative", "Neutral", "Mixed".
- themes: 1 or 2 short lower-case noun-phrase labels (max 4 words each) saying what the text is about, e.g. "wrong balance", "settle up flow", "free limit", "awkward to ask". Reuse the same wording for the same idea across reviews.
- problem: the user's main problem in plain words (max 12 words), or null if there is none.
- positive: what the user valued (max 12 words), or null.
- return_signal: what the text says about HOW FAST expenses get settled, exactly one of:
    "settled_quickly"  the writer describes THEIR OWN group settling within days or straight away (for example "we settle up the same night")
    "left_open"        the writer describes THEIR OWN group's balances staying unpaid for weeks or months, or someone who never pays
    "generally_quick"  a general statement that people settle quickly or that the app stops people delaying (not about the writer's own group)
    "generally_slow"   a general statement that people pay late, forget, avoid or dislike asking ("nobody likes chasing", "slow payers")
    "none"             nothing of the above (most texts: praise, bugs and feature requests say nothing about settling speed). Do NOT guess from tone or star rating.
- key_quote: the single most informative exact sentence (or part of it) from the text.

OUTPUT: a JSON object {"results": [ ... ]} with exactly one object per review, in the same order as the input. JSON only."""

UPLOAD_THEME_SYSTEM = UPLOAD_CONTEXT + """

You are grouping short theme labels (each with the number of reviews using it) into AT MOST FIVE major themes. Use only the labels given; every label must be assigned to exactly one theme, copied exactly. Give each theme a clear name (max 6 words) and a one-sentence description. Do not add labels that are not listed.
Return JSON: {"themes": [{"name": "...", "description": "...", "labels": ["exact label", "..."]}]}"""

UPLOAD_INSIGHT_SYSTEM = UPLOAD_CONTEXT + """

You are given computed statistics (counts and percentages were calculated by code: never change or restate them) and verbatim quotes with review ids, grouped by theme. Write grounded insights and product opportunities.

RULES
- Use ONLY the quotes and themes provided. Every supporting item must be {"review_id": "...", "quote": "..."} copied EXACTLY from the quotes provided for that id.
- Do NOT write any digits, counts or percentages in your text.
- Separate what people said (evidence) from your hypotheses; hypotheses must be labelled as such in their field names.
- Opportunities must not rely on automated reminders or nudges sent to people who owe, money rewards, points or gamification, or changes to how payments or UPI work. Look for other levers.
- 3 to 5 insights, each citing 1 to 3 quotes. At most 5 opportunities, each citing 1 to 3 quotes.
Return JSON: {"insights": [{"title": "...", "insight": "...", "supporting": [{"review_id": "...", "quote": "..."}]}],
"positive_experiences_summary": "2 sentences on what people valued", "negative_experiences_summary": "2 sentences on what went wrong",
"opportunities": [{"name": "...", "customer_problem": "what people said", "related_themes": ["exact theme name"], "why_it_matters": "...", "suggested_improvement_hypothesis": "a concrete change (hypothesis)",
"settling_link_hypothesis": "how it could help expenses get settled within 7 days (hypothesis)", "impact_score_1_to_5": 3, "supporting": [{"review_id": "...", "quote": "..."}]}]}"""

ASK_SYSTEM = CONTEXT + """

You answer ONE question about people who share expenses using ONLY the reviews provided (each has an id in square brackets).

RULES
- If the question is not about sharing or settling expenses, Splitwise, or what people say about them, set "in_scope": false and leave the other fields empty.
- If the reviews do not contain enough to answer, say so in one short sentence and set evidence_strength to "insufficient".
- Be SHORT and CRISP. "headline": the direct answer in at most 10 words. "answer": at most 2 short sentences (under 35 words in total), plain words, no review ids, no quotation marks, no lists.
- When the reviews disagree, say so in the headline or answer ("Mixed: ...") instead of picking one side.
- Describe what these reviews report, not what all users do. Do not use outside knowledge about the company. Do not write numbers or counts.
- Most reviews do not say how fast people settle. If asked about settling speed and the reviews are silent, say that.
- "citations": 2 or 3 items {"review_id": "...", "quote": "..."}; each quote is copied EXACTLY from that review, at most 25 words, chosen to show the strongest support (include one from each side if the reviews disagree).
Return JSON: {"in_scope": true, "headline": "...", "answer": "...", "evidence_strength": "strong|moderate|weak|insufficient", "citations": [{"review_id": "...", "quote": "..."}]}"""

PRESET_BRIEF_SYSTEM = CONTEXT + """

You are given one discovery question, the analysed answer to it (written from the dataset; its numbers were computed by code) and a few verbatim quotes.
Rewrite the analysed answer as a crisp brief for a product manager.

RULES
- "headline": the direct answer in at most 12 words.
- "answer": at most 2 short sentences (under 40 words in total). Use only facts in the analysed answer. Write NO numbers or percentages (they are shown separately), and never describe a share of reviews as a share of all users or as a settlement rate.
- Keep the caution that matters (for example, that few texts say anything about settling speed) in a few words if the analysed answer stresses it.
- No lists, no quotation marks, no review ids.
Return JSON: {"headline": "...", "answer": "..."}"""
