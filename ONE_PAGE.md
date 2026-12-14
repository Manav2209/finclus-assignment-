# One page: next week, and what to delete

## What this proves

Gates that stop, a determinism line with tests, a disagreement resolver that never silently overwrites, and an officer review that signs. Four reading agents plus A5 (in the binder) and A6 (memo), seven gates, 73 tests. Every number is a labelled assumption or derived from one. No external rule is cited.

## Build next week

1. **A5 to full strength.** The resolver now handles same-field conflicts (R1 class, R4 one-witness, R5 unknown). Missing: supersession pointers (R3), registry-vs-copy (R2), and lineage hashing on claims. Its best case still to build end to end: valuer Rs 8 lakh, DPR Rs 10 lakh, guidance Rs 7 lakh — keep all three, apply the lower-of policy for LGD, and show which value the decision used.
2. **Source-specific halt table.** Today every source timeout uses one 5% probability. The honest version distinguishes identity risk (GST), liability risk (bureau), security risk (CERSAI) and LGD uncertainty (valuation), with a different `p` and treatment per source. Keep the single crossover arithmetic; vary only the source-level p.
3. **Beta-Binomial PD module.** `PD = (alpha + defaults) / (alpha + beta + observations)` per band, with a credible interval and a calibration date. It does not make the estimates reliable — there is still no data — but it makes updating them transparent when defaults arrive.
4. **Evidence extraction layer.** Today the generator hands agents structured fields directly. The real pipeline is OCR → classification → claims with value, unit, document_id, page, source_text, verification status → deterministic recompute → a verified evidence ledger. Every fact traceable to a page.
5. **Reliability work.** Failure injection, human-override tracking on real files, consent-withdrawal handling, and structured observability: the not_performed rate, the suspiciously clean rate, and the override rate.
6. **Fix the plan doc.** `03_M2_risk_halt.md` still shows the flat 35% LGD. Align it with the cover-based grid.
7. **Measure touch time.** Record human versus machine actions per file in the ledger so the officer-hours claim is measured, not assumed.

## Delete

- Any agent past the six in the design. Agents 7 to 27 do not exist, and should not be added to hit a number.
- The flat LGD table in the plan doc. The cover-based grid replaces it.
- Any memo prose that is not generated from the decision record.
- Any second-opinion model pass. It adds cost and a second place to be confidently wrong.
- The claim "1000x". The defensible claim is about 240x on the clock and about 2x end to end, with coverage as the product.
