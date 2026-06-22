# Week 7 LLM Tiebreaker Report

This report defines the gray-zone escalation band and shows sample tiebreaker explanations.
The live app can use a local Ollama model for gray-zone cases, with a deterministic fallback so the pipeline, logging, and explanation template remain testable without API cost.

## Gray-Zone Band

- Lower bound: `0.74`
- Upper bound: `0.88`
- Rows evaluated: `6000`
- Rows escalated: `625` (10.4%)
- Errors inside gray zone after tiebreaking: `125` (20.0%)

## Escalation Logging

Every escalated pair records name A, name B, baseline score, convention-aware score, final score, rule, explanation, latency, and estimated cost.
The local tiebreaker uses `estimated_cost_usd=0.0`; a future LLM-backed version can fill this with real token cost.

## Sample Explanations

| Family | Pair | Rule | Decision | Explanation |
| --- | --- | --- | --- | --- |
| arabic_patronymic_chain | Mohammed bin Salman vs Omar bin Salman | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.80), the convention-aware score (0.80), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| chinese_romanization | Beijing Wang vs Pei-ching Wang | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.78), the convention-aware score (0.78), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| east_asian_family_first | Li Na vs Li Wei | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.79), the convention-aware score (0.79), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| mononym | Sukarno vs Suharto | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.85), the convention-aware score (0.85), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| nicknames_diminutives | Elizabeth Jones vs Eliza James | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.86), the convention-aware score (0.86), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| particles | Jean de Villiers vs Jean Villeneuve | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.85), the convention-aware score (0.85), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| south_indian_initials | R. Madhavan vs R. Mohan | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.83), the convention-aware score (0.83), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| transliteration_variants | Mohammed vs Mahmoud | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.86), the convention-aware score (0.86), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| western_given_surname | Rebecca Hall vs Rachel Hall | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.77), the convention-aware score (0.77), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain | Omar bin Said vs Ali bin Said | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.83), the convention-aware score (0.83), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain |  Mohammed bin Salman vs  Omar bin Salman | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.80), the convention-aware score (0.80), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain |  Omar bin Said vs  Ali bin Said | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.83), the convention-aware score (0.83), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain | Mohammed bin Salman  vs Omar bin Salman  | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.80), the convention-aware score (0.80), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain | Omar bin Said  vs Ali bin Said  | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.83), the convention-aware score (0.83), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain |   Mohammed bin Salman vs   Omar bin Salman | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.80), the convention-aware score (0.80), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain |   Omar bin Said vs   Ali bin Said | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.83), the convention-aware score (0.83), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain | Mohammed bin Salman   vs Omar bin Salman   | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.80), the convention-aware score (0.80), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain | Omar bin Said   vs Ali bin Said   | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.83), the convention-aware score (0.83), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain | 'Mohammed bin Salman' vs 'Omar bin Salman' | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.80), the convention-aware score (0.80), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
| arabic_patronymic_chain | 'Omar bin Said' vs 'Ali bin Said' | baseline | no match | Gray-zone tiebreaker recommends no match at 0.73. It reviewed the baseline score (0.83), the convention-aware score (0.83), and the applied rule (baseline). Escalated review rejected the match because the score is ambiguous and no specific name-pattern rule explains the similarity. |
