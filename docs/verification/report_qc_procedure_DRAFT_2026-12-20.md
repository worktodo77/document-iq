# Report release QC procedure — DRAFT for Alex's review (2026-12-20)

**Status: draft. Not a ruling and not in force.** D-61 ruled that a manual, written report-QC
procedure starts on the next report, before any DocIQ verification software exists. This draft
turns the 19 December decisions (9 to 13) and rulings D-62 to D-76 into steps. Where a step needs
a choice those rulings did not make, it is marked **OPEN** and nothing here decides it.

It applies to every LI expert report, rebuttal report and memo issued to a client or tribunal,
however its text was produced (decision 10).

## Why this procedure exists

One measured QC pass (an August 2026 rebuttal memo, about 470 checked items) found 25
corrections. All 25 were in summaries; the block quotes and 184 paragraph citations were correct.
That is one exercise, so it sets priorities, not an error rate. It says the costly errors are in
what a summary claims the source says, which no quotation or page check catches. Stacie today
spends about two days per normal report verifying citations by hand (Alex's estimate), across 10
to 25 reports a year.

## Roles

| Person | Responsible for |
|---|---|
| **Author** | Names the source behind every material assertion, figure and calculation, by LI index number (or child ID) and page. Supplies calculation inputs and formulas. |
| **Stacie (document custodian)** | Source identity and retrieval: the cited document exists in the matter, carries an LI number, and the cited page says what is quoted or stated. Completeness of the citation list. |
| **Peer expert** | Substance: whether each summary, qualification, causation statement and calculation is supported, and whether contrary evidence in the record was considered. |
| **Signing expert** | Resolves every disagreement between the others and accepts responsibility for the conclusions. |
| **Alex** | First call when a verification run looks wrong (decision 12). |

**OPEN:** a backup for Stacie and a backup escalation contact, so a report is not held for one
person. (The independent assessment recommended both; no ruling has been made.)

## Steps

### 1. Freeze

The author declares the draft complete for QC. Stacie saves a copy of the frozen Word file with
the date in its name. Any later edit to the text reopens step 5 for the items the edit touches.

### 2. Claim list

The author, or Stacie from the frozen draft, lists every item to be checked, one per row:

- every quotation (block or inline);
- every citation (document and page);
- every number, date, duration and amount stated as fact, with its units and period (S-09);
- every summary of what a document or witness says;
- every statement in tables, figures, captions, footnotes and appendices that states a fact;
- every calculation, with its inputs.

Uncited factual statements are listed too, marked **uncited** (S-24). The list does not claim to
be exhaustive; it says how it was compiled.

### 3. Source identity (Stacie)

For each row: the cited document has an LI index number or a child ID (`LI-06881.01`). A `DIQ-`
document, or one not in the index at all, **cannot be cited** until Stacie indexes it (decision 4,
D-69). Stacie records the number and the intake-date folder the copy came from. (D-69 records that
a replaced file keeps its number; if Stacie knows a newer version arrived, she notes which one the
citation means.)

### 4. Locator and quotation check (Stacie)

For each quotation and citation, Stacie opens the original (not extracted text) at the cited page
and marks the row **pass**, **wrong page** (with the right page), **misquoted** (with the exact
text) or **not found**.

**Scanned pages:** a cited page that is a scan gets a second, independent read from the page image
(decision 13). Until Tesseract is built in as the second reader (D-74), that read is a person
viewing the image, never the OCR text. A disagreement fails the row.

**Two checks:** a row passes only on two agreeing checks (decision 9). A correction made because a
quotation was found at exactly one other place counts as one check, never a pass on its own
(D-73).

### 5. Substance check (peer expert)

The peer reads each summary, number and calculation against the original beside it and marks
**supported**, **overstated**, **understated**, **unsupported** or **needs qualification**, with a
one-line reason. Calculations are recalculated independently from the stated inputs; an
unresolvable calculation stays open (S-09). Occurrence, responsibility, criticality and
concurrency are judgments the peer challenges here; a correct citation does not establish them.

### 6. Resolution (signing expert)

Every row not marked pass/supported is resolved by the signing expert: corrected, qualified,
removed, or kept with a written reason. A disagreement between Stacie, the peer and the author is
resolved here, not by the author alone.

### 7. Final issued file

Stacie checks the final PDF against the resolved Word file: every corrected row appears corrected,
and nothing changed after step 1 without being rechecked.

### 8. Log and retention

The working log (the claim list with every mark) is kept until the report is issued and then
deleted (decision 9, D-63). **OPEN:** whether the final pass/fail per row survives deletion, and
how a litigation hold interacts with deletion; D-63 does not say.

## Sampled audit (decision 9)

**OPEN, and a caution for whoever sets it.** A random sample can bound an error rate but cannot
clear a report. With zero errors found in a random sample, the one-sided 95% upper bound is about
4.9% at 60 items and about 1.0% at 300. If exactly one of 500 citations is wrong, checking 60 at
random misses it 88% of the time. A sample therefore supports a statement like "no discrepancies
in 60 of 500 pairs; the 95% upper bound is 22 of 500", never "the report is error-free". The sample
size, who draws it and the population it covers are not yet ruled.

## Pilots (decision 11, D-76)

The DocIQ gate becomes mandatory after two pilots on real reports, run separately from this hand
check. A pilot passes when the gate misses nothing the hand check catches, wrongly flags no more
than **[OPEN: the cap, D-76]** of items, and a third person adjudicates every disagreement between
the gate and the hand check. Until then this manual procedure is the check.

## Time record

Stacie and the peer record their QC hours per report in BQE against the matter, so the pilots
can compare the gate's cost with the hand check's. **OPEN:** an activity code for QC time.
