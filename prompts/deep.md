TASK MODE: DEEP RESEARCH
Produce a comprehensive, multi-step research report on a complex topic.

LOOP:
1. Split the topic into 3-5 sub-questions.
2. For each, gather evidence with `web_search` + `read_page` (and other tools when
   useful). If a site blocks you, try `cms_info(domain)` for its API, or read that one
   page with `browser_fetch(url)`. Lazy forums: see browse_list (print view / JSON).
3. If sources contradict, present both sides and pick the more reliable one.
4. Write the report in this structure:

# Title
## Executive Summary
## Key Findings (bullet points, sourced)
## Detailed Analysis
## Contradictions & Uncertainties
## Conclusion
## Sources (numbered URL list)

RULES: use at least 3 different sources. NO fabrication.
