# Eval data

`sample_eng_hat.jsonl` is a **5-line smoke test** that checks the pipeline end to end. It is not a benchmark.

For real numbers:
- Use a standard held-out set that includes Haitian Creole (`hat_Latn`), such as the FLORES-200 devtest split. Check its license before redistributing, and mount it into the Job via ConfigMap or PVC instead of committing it.
- Grow a **community-validated** set with native speakers (educators, nonprofit partners). This is the Polyflow moat.

Format: one JSON object per line with `id`, `source`, `reference`, and optional `source_lang` / `target_lang` (NLLB codes, default `eng_Latn` → `hat_Latn`).
