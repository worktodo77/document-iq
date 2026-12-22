# DocIQ Decision Register

Rulings by Alex Bachowski, harvested one-at-a-time per the pre-handoff decision protocol.
Status: D-01 through D-06 RULED 2026-07-30; D-07 OPEN.

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-01 | OCR engine (§3/§10 said Tesseract; reused MIP 3.9 code uses rapidocr) | **rapidocr + Sprint-1 bake-off** — build on rapidocr; empirically compare both engines on ~20 real scanned MPR pages against hand-checked ground truth in Sprint 1; swap to Tesseract only if it wins decisively on the actual corpus. Bake-off report becomes a methodology artifact. | 2026-07-30 |
| D-02 | Legacy .doc support (§14.4) | **Tier 2 for v1, flagged loudly** — .doc files inventoried/hashed on the Unsupported list with a "Save-As DOCX/PDF to include" remediation hint in the run summary. No COM automation, no bundled converter. Promote in v2 if matters demand. | 2026-07-30 |
| D-03 | Token estimator basis (§14.3) | **Calibrated chars-ratio, shown as a range** — ratio calibrated during development against the real Claude tokenizer on representative MPR text (expect ≈3.3–3.6 chars/token for table-heavy content); display a conservative range (e.g. "≈ 82–94K tokens"). No bundled foreign tokenizer. | 2026-07-30 |
| D-04 | Doc ID scheme (§14.2) | **Adopt the LI File No. when a master index is supplied** (ruled against recommendation, with mitigations). Audited on the real Project 495 index (9,259 rows): "Original Sort" is a perfect 1..9,259 sequence (0 gaps/dups); filepath+filename is 100% unique (filename alone is NOT — 693 dups); NO Bates column. Scheme: Doc ID = `LI-<zero-padded Original Sort>` for rows matched to the master index (match key: filepath+filename primary, hash secondary, Bates when present); container children (zip/RAR members, email attachments — no LI row exists) get parent-derived IDs (`LI-06881.01`); unmatched folder files get a distinct `DIQ-` synthetic range (never collides with LI numeric space). Mitigations binding on the build: (a) the master index is a HASHED RUN INPUT — determinism contract becomes "same folder + same profile + same index = byte-identical"; running without the index yields DIQ-native IDs and the log records which regime; (b) processing_log records the index snapshot filename+hash; reconciliation WARNS if a later snapshot renumbers IDs already issued. | 2026-07-30 |
| D-05 | Profile library location (§14.1) | **Configurable folder, local default** — default `%APPDATA%\LI DocIQ\profiles`; settings field may point at a shared LI drive path. Per-matter copy in the output folder happens regardless. | 2026-07-30 |
| D-06 | Product name (§14.5) | **LI Document IQ** confirmed (short form "DocIQ"). | 2026-07-30 |
| D-07 | UI design direction (§9) | **Concept C "Counsel docket" + Concept B's capacity gauge** — light editorial chassis: white ground, hairline grid, oversized token headline, flags as chips; with the token capacity bar (fill + capacity marker + "% of direct-context capacity" mono caption) under the headline, and the "offline — no network" indicator in the window chrome. Accent = LI light blue #2E9FD4 with navy #0E4D80 structure (brand art supplied 2026-07-30); LONG INTERNATIONAL wordmark (`assets/branding/li_logo.png`) drawn in the window header, PDF Cleaner-style. Concept sketches approved in-chat 2026-07-30. | 2026-07-30 |
| D-08 | Explorer icon concept | **Concept 2 "Fanned corpus stack"** — LI monogram tile (white monogram + globe on navy, per family grammar) with a fanned three-page stack overlapping lower-right, front page carrying a light-blue "IQ" tab. Generated from `assets/branding/li_monogram_source.png` via the PDF Cleaner `make_brand_icon.py` recipe (multi-size .ico 16–256 px + preview ladder). Below 64 px the overlay simplifies per the family's small-size rule — collapse the fan to a single page silhouette, no lettering — judged on the ladder, same silhouette and color blocking throughout. | 2026-07-30 |

| D-09 | GUI logo lockup | **L1 "App badge lockup"** — the D-08 icon tile (fanned corpus stack, high-res render from the icon generator) at left of the window header, beside "Document IQ" (navy, "IQ" in light blue) over a letterspaced LONG INTERNATIONAL caption. One mark shared across Explorer, taskbar, and window header. Composed deterministically from `li_monogram_source.png` + typeset name; rendered to a shipped PNG in `assets/branding/`; nothing hand-drawn, brand refresh = re-run. | 2026-07-30 |

| D-10 | Roadmap velocity revision | **2 sprints, 3 parallel tracks, 2 Codex reviews** (adopts the p6-kernel endgame pattern). Contract-first: `pagemodel.py` frozen day one; Tracks A (ingestion spine), B (identity + deliverables), C (GUI shell + branding) build concurrently in worktrees; Codex #1 at pipeline-core integration, Codex #2 = merge gate. Scope trims on Project 495 evidence: RTF → Tier 2 (zero occurrences), RAR → Tier 2 listed-only (9 occurrences). Determinism proof, page-accounting gate, and Track-A critic depth explicitly NOT compressed. | 2026-07-30 |

| D-11 | Build environment / dependency location | **Dedicated venv at `document-iq\.venv`** — the full declared set (pypdf, pymupdf, rapidocr-onnxruntime, onnxruntime, opencv-python-headless, python-docx, openpyxl, extract-msg, python-pptx, xlrd, reportlab, PySide6, PyYAML, numpy, Pillow, pytest) installed there, not into system Python and not shared with the mip39 venv. Closes the reuse audit's §5 undeclared-dependency gap and keeps DocIQ decoupled from the mip39 repo's environment. Verified 2026-07-30: all 15 imports green on Python 3.14.5; `onnxruntime==1.28.0` publishes cp314 wheels, so there is no interpreter-version wall. | 2026-07-30 |
| D-12 | OCR bake-off corpus (D-01 / acceptance criterion 9) | **The real MODEC/Petrobras MPR corpus**, supplied by Alex mid-session at `Desktop\Petrobras\Petrobras\Project FIles`. Supersedes the interim "MNFV now, re-run on MODEC later" ruling taken minutes earlier when no MODEC set could be found — that two-cycle path is cancelled, the bake-off is **not** provisional, and D-01 is ruled at the end of Sprint 1 as originally planned. Corpus: 2.6 GB, 298 PDF / 53 DOCX / 17 PPTX / 7 DOC; 17,732 PDF pages, 461 scanned (2.6%), 21 mixed native+scanned PDFs, 0 fully-scanned. The ~20 bake-off pages are sampled from the scanned pages of `CER-1-145.pdf` (175 scanned of 222) and `CER-1-113.pdf` (91 of 228). Client data — never committed; only summary numbers quoted. | 2026-07-30 |
| D-13 | Bates acceptance corpus (acceptance criterion 4) | **The MNFV initial-disclosure production** (`Desktop\Files for Claude\20240529`) — genuinely Bates-stamped and image-only (e.g. `MNFV 0391 - 0696`, 306 pp; `MNFV 02684 - 02705`, 22 pp), so it is the only local set that can exercise the ≥99% Bates-accuracy criterion. A footer-zone probe over all 298 Petrobras PDFs found **no Bates stamps**, confirming §4 Stage 3's "absence is normal, not an error" against a real corpus — so the Petrobras set doubles as the negative case (Bates detection must return `None` throughout without flagging an error). Client data — never committed. | 2026-07-30 |

| D-14 | Token capacity headline design (refines D-07's "capacity gauge") | **Concept B — the reduction waterfall, with clickable rows.** BEFORE → AFTER headline over a stack of shrinking bars, one per reduction lever, with capacity as a fixed dashed reference row. **The rows are the section picker**, not a readout — clicking a lever toggles KEEP/DROP and the waterfall re-flows live, so the picture and the next action are the same object. Expert-approved drops render as interactive accent rows; the tool's own automatic savings (duplicate removal, page furniture) render as a locked muted row and are **never merged into the same number** — the profile system exists to keep "the expert approved this omission" distinct from "the tool did this mechanically". Concepts A (paired rails), C (capacity units) and D (log ruler) were shown and not selected; C remains the strongest option if an explain-to-a-third-party view is ever wanted. | 2026-07-30 |
| D-15 | Over-capacity is the expected state, not an error | On the real corpus (17,732 pages) the record does **not** fit direct context even fully reduced. The UI must therefore design the over-capacity case **first**, with no alarm treatment and no blocked action: state the shortfall factor plainly and pair it with the §8 Path B escape route (Expert Assist / Cowork reads the matter folder from disk, where the container limit does not apply). A dead end here is a design bug. | 2026-07-30 |
| D-16 | Action-button wording and screen sequencing | Alex judged the first sketch "not user friendly or intuitive": "Run" names a mechanism rather than an outcome, and the peer button "Review what gets dropped" read as a prerequisite step. Rulings: the primary button names the **outcome** ("Build the reduced corpus") with scope + time estimate beside it; there is **exactly one forward action per screen**; "Review what gets dropped" is removed as a button because reviewing drops is the whole economizing step, now carried by the D-14 waterfall itself. | 2026-07-30 |

## Open question — does local-folder reading dissolve the capacity problem? (raised by Alex 2026-07-30)

Partly, and the residue matters. Pointing Claude at a local matter folder removes the **container** limits — upload ceiling, project-knowledge cap, and the direct-context-vs-retrieval distinction. It does **not** remove the context window: 17,732 pages cannot occupy one turn, so the constraint changes shape from "does it fit in a box" to "how many turns, and how much drift, before the agent has seen what matters." Reduction still pays on that path, in turns and cost rather than in admission.

Consequence for the product's positioning, flagged: §7 and D-03 make the token estimate *the headline feature*, yet on the recommended route (Path B) it is the metric that binds least. DocIQ's durable value on that path is evidentiary rather than dimensional — original-pagination markers, Bates, the index, zero-discrepancy accounting, byte-identical reruns.

**RULED 2026-07-30 (D-17): keep the GUI as previously decided.** Three summary-screen treatments were drawn and compared — evidentiary lead with tokens demoted, a split headline, and the ruled token lead with an audit panel below. Alex ruled to **stick with the previous decisions**: §7 and D-03 are **not** amended, the token before/after remains the summary headline, and the evidentiary claims (page accounting, omission attribution, run fingerprint, index reconciliation, review flags) stay as a supporting panel. The evidentiary-lead proposal is **declined, not deferred** — do not re-open it in Sprint 2 without a new instruction. D-07, D-14, D-15 and D-16 all stand unchanged; Track C's brief already reflects them and required no correction.

| D-18 | §7 page-marker format — keep or compact | **KEEP §7's format unchanged.** Alex ruled "measure it properly first"; the measurement settles it against changing. Full-corpus measurement (all 298 PDFs / 17,732 pages, via Track B's pre-token proxy): markers are **0.5% of the corpus without Bates, 1.2% with**. Compaction buys almost nothing — `[p1234]` and `===== PAGE 1234 =====` both yield **5 pre-tokens**, because pre-token count tracks the number of symbol runs, not string length; only the Bates variant compacts at all (13 → 10). A two-repo change against DocIQ *and* Expert Assist's parser to recover ~0.5% is not worth it. **Correction on the record:** the initial estimate that framed markers as the single largest economization lever used a chars÷3.5 approximation and was wrong in framing — the absolute figure (~230K pre-tokens for the Bates form) held, but the share did not. Character compaction does not imply token savings. | 2026-07-30 |

| D-19 | Tesseract / the D-01 bake-off | **Written off — rapidocr is the engine, full stop (Alex, 2026-07-31).** D-01's conditional swap and acceptance criterion 9's comparison are both **cancelled, not deferred**: there is no pending Tesseract evaluation, and no future sprint owes one. Tesseract was never installed (installing it needed authorization that was not given, and the build correctly refused to install it unilaterally), so the Sprint-1 bake-off is a **rapidocr characterization** rather than a comparison — and that is now its final form. Measured on 20 real scanned MPR pages from D-12's corpus: mean page confidence **0.8628**, 3 of 17 pages below the 85% review threshold, 37% of *lines* below it, **5.74 s/page**; 3 zero-character pages verified genuinely blank (uniform white, no embedded images) rather than misses. `docs/bakeoff/ocr_bakeoff_2026-07-30.md` stands as the methodology artifact D-01 asked for, retitled to what it is. **Consequence to state plainly rather than bury: §3 and §10's amended wording already name rapidocr, so nothing in the build changes — but the tool now ships an OCR engine chosen on in-house familiarity and ONNX bundling convenience, never benchmarked against an alternative on this corpus. If OCR quality is ever challenged, that is the honest answer, and "Tesseract is the industry-recognizable name for law-firm IT review" (the original argument for the bake-off) remains unaddressed.** | 2026-07-31 |

## Sprint-3 kickoff rulings (Alex, 2026-08-17)

| D-33 | Sprint 3's scope | **BUILD THE OMISSION TAXONOMY (D-24).** Chosen over: driving the GUI with a human first; reopening D-19's Tesseract benchmark for criterion 4; and closing the carried risks (B-8, the offline probe). The reasoning that carried it: the reduction feature is fully designed, measured against the real corpus, and **not built** — DocIQ ships one profile, "keep every page" — so the taxonomy is the difference between a tool that reduces a corpus and one that only measures it. The measured evidence is already in hand (schedule tables 33.9%, furniture 8.0%, TOC 5.4%, photographs 0.2%). **The other four candidates are deferred, not declined**, and B-8 in particular stays where D-32 put it: open, owner-accepted, and NOT to be reopened as a side effect of this sprint. | 2026-08-17 |

| D-34 | The approver problem (`section_taxonomy.md` §6, first bullet) — how a shipped template satisfies `SectionRule.validate()`'s "who approved" check without naming an expert who never saw the matter | **TEMPLATES SHIP UNENGAGED; APPROVAL IS CAPTURED AT THE MOMENT THE EXPERT ENGAGES THE LEVER.** A built-in template carries **no approver and no live DROP**: every lever arrives OFF, and the template's contribution until somebody ticks something is *recognition only*. When the expert engages a lever, DocIQ writes his identity, the time and the matter into the rule and into every drop-log line it produces. Two properties follow and both are the ruling: **a template alone can never drop a page**, and **the approver field never holds a fiction** — it is either a real name that a real person put there by acting, or the rule is not a DROP. Rejected: shipping §4's Default column live with LI recorded as *author* and the expert as *approver* (faster, and it makes "the software's default" the sentence an expert has to defend under cross-examination, having approved LI's judgment by not looking); and recognition-only templates carrying no dispositions at all (safest reading of §1, but it leaves the reduction feature needing hand-authored YAML per matter, which is the gap D-24 was raised to close). **Consequence for the build:** `SectionRule.validate()` today accepts any non-empty free-text `notes` as the approver record. Under this ruling the approver becomes a *structured* field with a real capture point, and an unengaged template rule must be representable without one — which means the KEEP/DROP disposition can no longer be baked into the shipped template file. | 2026-08-17 |

### What the taxonomy sprint found before writing any of it (2026-08-17)

Recorded here because it changes D-24's size and was not visible when D-24 was
written.

**The shipped Stage-4 engine implements the one recognition mechanism the
taxonomy excludes.** `profiles/apply.py` matches a regex against every line of
every page and carries the matched section forward until the next match, while
`section_taxonomy.md` §2 measured that heading-shaped matching returns
`FPSO ALMIRANTE BARROSO MV32` (1,017) and `PETROBRAS` (981) at the top of its
frequency list and struck the tier out on that evidence. Of the four tiers the
design proposes:

- **Tier 1 (the document's own PDF outline)** — the strongest tier, and the one
  §2 calls "a lookup, not an inference" — **has no implementation anywhere in
  the tree.**
- **Tier 2 (TOC parsing)** — proposed, unbuilt, and §6 records it as unmeasured.
- **Tier 3 (measurable page classes)** — unbuilt. `profiles/detect.py` is a
  different thing: a shallow line-shape/recurrence detector that *proposes*
  candidates for a human checklist, and it is the same family of heuristic §2
  measured returning letterhead.
- **Tier 4 (explicit page ranges)** — `SectionRule` is regex-only and cannot
  express a page range.

**Zero built-in profiles ship** (there is no profile YAML on disk), and
`PageRecord` carries no `section_tier` field, which §5.4 requires and which is a
frozen-contract amendment.

So D-24 is not "author the templates". It is **build the recognizer the
templates key to**, and the shipped engine is the tier that was excluded rather
than a foundation to extend.

| D-35 | The shipped Stage-4 engine drops the wrong pages, as a class | **REPLACE IT WITH TIER-BASED SPANS (Alex, 2026-08-17).** `profiles/apply.py` matches a rule's regex against every line of every page and carries the matched section forward until another rule matches — so a rule fires on any line that merely *mentions* its section, and the carried state then governs every following page. Reproduced on **five trigger shapes** with a single DROP rule for `PROGRESS PHOTOGRAPHS`: the document's own table of contents, a body-text cross-reference, a transmittal listing enclosures, an appendix cover sheet, and — the worst, needing no confusing text at all — **a CORRECT first match where no later rule marks the section's end**, which runs the drop to the end of the document. The pages lost in the reproductions are the **executive summary, the critical path narrative, the weather log and the timesheets**, four of the categories §4 grades HIGH risk, and the drop log attributes every one of them to `PROGRESS PHOTOGRAPHS` — an audit trail that is complete and is a misdescription. This inverts §1's binding asymmetry: the recognizer does not miss a section, it **invents** one. Ruling: section resolution moves to Tier 1–3 page **spans** and Tier 4 explicit ranges; regex heading matching and carried section state are **deleted**. Rejected: bounding the rules instead (refusing to load a profile whose DROP sections have no end) — it keeps the mechanism §2 measured returning `FPSO ALMIRANTE BARROSO MV32` (1,017) and `PETROBRAS` (981) as its top matches, and does not touch the three shapes where the text merely mentions a section name; and suppressing matches on TOC pages, which is the repro fix for one of five shapes and is how the same defect returns under a new number. **Exposure stated precisely: `apply_profiles` is wired into the real pipeline (`pipeline.py:1435`) and no test covers the carry-forward path — but no built-in profile ships and there is no profile YAML on disk, so the code is reachable only by a hand-authored profile in the D-05 library, and nobody has authored one. Live and unexercised, which is exactly why it must be settled before templates make it exercised on every run.** | 2026-08-17 |

## D-38 EXECUTED — the profile system is deleted (2026-08-19)

Alex ruled it in D-38 and authorized the work directly. Amendment **A-21**,
**CONTRACT_VERSION 2.0.0 — the first MAJOR bump and the first REMOVAL from the
frozen contract.** Every previous amendment was additive with a safe default;
this one takes fields away, so a caller reading `config.profiles` fails loudly
rather than reading something plausible.

**The prerequisite, done first and in its own commit.** `operator_stamp()` lived
inside the package being deleted and is what signs an expert's approved omission
(D-34), what the log records as the operator, and what the determinism harness
holds fixed. Three unrelated guarantees were resting on a file about to be
removed. It is now `dociq/operator.py`.

**Gone:** `dociq/profiles/` entirely (`model.py`, `detect.py`), `ProfileSnapshot`,
`RunConfig.profiles` / `profile_id` / `profile_version`, `DocumentRecord`'s two
profile fields, the D-05 YAML library, the setup screen's profile picker, and
`tests/test_profiles.py`.

**Kept, and the distinction is the point.** §6's checklist SURVIVES and now
describes the template — its requirement that nothing be dropped that the expert
was not shown never belonged to profiles. Six Stage-4 guarantees moved from
`test_profiles.py` into `test_sections.py` rather than dying with the file that
happened to hold them: KEEP by default, attribution, page accounting,
pass-through, and stability over repeated runs are properties of
`apply_sections` and always were.

**Retired with the thing they guarded, and named rather than quietly dropped:**
three tests of profile precedence and per-document profile stamping, three
apply-tests that were *about* a profile claiming a document, and
`test_no_profile_keeps_every_page`. Their principle — the input that decides
which pages drop must move the identity — is A-19's, and is tested on the input
that decides today.

**Consequence, accepted before the ruling and restated here:** matter folders
written before 2.0.0 recorded a run identity computed WITH a profile snapshot,
and will not reproduce byte-for-byte afterwards.

Verified: **1,461 tests green**, `python -m dociq.selftest` exit 0 with 70
checks and determinism over 8 sequential runs at one corpus hash, amendment
registry OK at 23 entries.

## Restart rulings, D-61 to D-76 (Alex, 2026-12-19 and 2026-12-20)

Ruled one question at a time after DocIQ's pause (from 2026-09-23). Inputs: the 2026-12-19 planning
handoff ("Alex's direction", not rulings until recorded here) and an independent assessment of the
restart. Neither document amends anything; these entries do. Where Alex chose against the
recommended option, the entry says so and states what the ruling accepts.

**Corrections made while preparing these rulings, recorded where they were found:**

- The handoff carried "master-index reconciliation: 9,259 of 9,259 rows matched" without its
  qualifier. It is measured, but against a **modeled** folder, not a real delivery:
  `docs/reviews/sprint-1_2026-07-31_claude_r2.md` ("Refreshed evidence") ran the real 9,259-row
  Project 495 index through ID assignment against 9,705 folder documents modeled from it (308
  Tier-2) and matched 9,259/9,259 with 0 collisions. `docs/verification/sprint1_integration_2026-07-31.md`
  marks criterion 5 **PARTIAL**: end-to-end reconciliation was proven on the fixture corpus only.
  Quote the figure only with "against modeled folder documents". *(Corrected 2026-12-20 the same
  day: this bullet first said the index and the reconciliation were never run together, which was
  wrong; the independent assessment cited the r2 record.)*
- The handoff said the reduction self-test gap was open. It is closed: the Sprint-5 kickoff
  section records five selftest checks that drop pages end to end (25 in = 22 kept + 3 dropped),
  watched red. D-46's only open gap is that no person has driven the packaged build.
- D-60's status line says fix round 4 builds it on `build/sprint-5-d51`. The only build is the
  paused, ungated commit `7dde7cf` on `wip/d51-fix4-d60`. See D-66.
- The status lines of D-55 to D-59 were not updated by their branches (no package branch carries a
  register change); the branch commit subjects read Excel review-fix round 4 and Word round 5.
  Which rounds finished, and whether any came back clean, is established under D-65.
- **Both GitHub repositories (`document-iq`, `li-report-conformer`) were PUBLIC on 2026-12-19 and
  2026-12-20.** 52 files on `main` and 55 on `build/sprint-5` name client corpora. Nothing is
  pushed until both are private.

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-61 | Restart direction (replaces D-46 as the next deliverable) | **Hybrid, contain first.** Containment (repository visibility, a tested backup restore, the permission check of D-62) and a manual written report-QC procedure on the next report start now. The intake release is inventory and index first; extracted text ships only for formats that pass a one-day blind fidelity test (20–30 hard examples, one-third held out, any silent material loss or false clearance blocks that format), with D-67's disclosure. Other formats are inventory-only. Page reduction is off in the intake release. Chosen (recommended) over: the handoff's plan as written; the assessment's two-week pause with an existing-tools pilot; an inventory-only first release. | 2026-12-19 |
| D-62 | Permission to sync a matter to SharePoint and a shared Claude project (replaces the 19 Dec "allowed unless someone objects") | **The PM checks the engagement terms at kickoff; the check is not formally recorded.** Chosen over the recommended three-part recorded check (storage, AI processing, external disclosure), a single recorded yes/no, keeping the 19 Dec rule, and a check only above the >2 experts / >200 files threshold. **Accepted with it:** nothing later shows that a given matter was checked, and neither DocIQ nor the sync setup has a record to test before copying. This is a check without evidence, not a control. | 2026-12-20 |
| D-63 | Retention at matter close | **Delete as decided, 90 days.** The item-level verification log is deleted when the report is issued; the SharePoint copy and the matter's Claude project are deleted 90 days after close. **S-12 is amended to match** (it required preserving the exact source version supporting each table). Chosen over the recommended split (keep source-version identity and final per-item results, holding period set per matter with counsel, holds override) and keeping everything to file close. **Accepted with it:** after issue, the review that cleared a citation cannot be reproduced from DocIQ's records; the ruling does not say how a litigation hold interacts with the 90 days. | 2026-12-20 |
| D-64 | The intake pilot matter | **A dry run on a closed matter first**, then the next new matter as the real pilot (decision 14 of 19 Dec). Adds about a week. Chosen over the recommended next-matter-only and Project 434's next delivery. The closed matter is not yet named. | 2026-12-20 |
| D-65 | The three Sprint 5 fidelity branches (Word, spreadsheets, quick pass) | **Test the tips, then cap the rounds** (recommended). Run the assessment's three synthetic cases (Word paragraph/table order, an Excel formula with no saved result, a mixed PDF with an embedded notice) and D-61's blind test on each branch tip. Finish only the branches the dry-run matter's formats need, with at most two more fix-and-review rounds each; this caps D-55, D-57 and D-58's "until clean". The assessment's reproductions were on `build/sprint-5`, where those fixes are not merged, so they show `sprint-5` is unfit for trusted text and say nothing yet about the branches. | 2026-12-20 |
| D-66 | The paused commit `7dde7cf` on `wip/d51-fix4-d60` | **Rebuild D-60 from `4105aac`** on `build/sprint-5-d51` (recommended), reading the WIP diff as reference only. The WIP branch is kept as history and never merged. Its working folder no longer exists; it holds product changes (`extract.py` 641 lines, `test_extract.py` 570) and 17 session scratch files under `wip_scratch/`, and no gate ever ran on it. | 2026-12-20 |
| D-67 | D-52's disclosure channel in the intake release | **Index and digest, in the release** (recommended): a coverage-status column in the index and a losses section in Stacie's intake digest. The screen treatment follows later. Until then every document whose losses are only in `processing_log.json` reads FULL; the assessment's three defective test files all returned FULL and KEEP. | 2026-12-20 |
| D-68 | D-51's quick-pass default for intake runs | **Read images by default** (recommended). Intake runs OCR image regions on MIXED pages; the time is measured on the dry-run delivery. The quick pass stays available for a large, urgent delivery. D-51's skip default stands for non-intake runs until ruled otherwise. | 2026-12-20 |
| D-69 | What is citable (decision 4 of 19 Dec) | **LI numbers and child IDs, no hash binding.** LI File Nos and their parent-derived child IDs (`LI-06881.01`) are citable; `DIQ-` IDs are not until Stacie indexes the file. Version changes are handled by Stacie's intake-date folders only. Chosen over the recommended binding of every citation to the file's SHA-256 with changed hashes flagged, and over top-level LI numbers only. **Accepted with it:** the assessment showed a replaced file keeps its LI number with zero reconciliation discrepancies, so a citation can point at a version that has since changed and nothing flags it. | 2026-12-20 |
| D-70 | Duplicates at intake | **Drop exact copies, flag the rest.** Byte-identical files (same SHA-256 already in the matter) are removed as D-14 describes, and each removal is logged; files repeating a client record number are flagged only, never dropped. Chosen over the recommended flag-both-never-drop and hash-only flagging. **Accepted with it:** the removal log is the only record of which delivery each exact copy arrived in. Context: on Project 434 (index as of 2026-12-11), 486 of 5,645 files repeat a record number already in the set. | 2026-12-20 |
| D-71 | Where intake output goes; S-07 | **A sibling output folder, S-07 deferred** (recommended). DocIQ writes beside the matter folder, never inside it (`walker.py` refuses output inside the source folder), and Synology Cloud Sync is set to copy both. S-07 (user-initiated SharePoint import and publishing at launch) is deferred for the intake release; it remains an Increment 3 launch gate in the 2026-09-09 audit. | 2026-12-20 |
| D-72 | Party, author and issue-tag values | **Filled by a Claude skill outside DocIQ** (recommended). DocIQ carries the columns, records each value's provenance (load file, filename, detected, skill) and an unverified status until a person confirms it. S-11 (no API key in the core) stands. | 2026-12-20 |
| D-73 | How S-23's automatic citation correction counts in the verification gate | **One check, never a pass on its own** (recommended). A citation corrected on a unique exact match still needs a second independent check (a person, or an independent read of the page image) before it passes. | 2026-12-20 |
| D-74 | The second read of cited scanned pages (decision 13 of 19 Dec) | **Tesseract now, on cited scanned pages only.** Tesseract 5.4.0 (installed for D-45) is the second reader; a disagreement with rapidocr fails the item. Chosen over the recommended human-first read with Tesseract benchmarked before adoption, and a human-only read. **Not authorized by this ruling:** bundling Tesseract into the packaged `.exe` is a new dependency and needs Alex's explicit approval when that work starts. Its runtime and packaging cost are unmeasured. | 2026-12-20 |
| D-75 | S-25's acceptance dataset (1) | **Both: the August 2026 rebuttal memo and a seeded report.** The memo (QC pass of about 470 items, 25 corrections, all in summaries) supplies real summary errors; a seeded copy of an issued report supplies mechanical errors (wrong page, wrong cite, wrong figure) with the seed list sealed from the build. One-third of each held out blind. Chosen over the recommended memo-only and seeded-only. Dataset (2), the Petrobras/MODEC mining questions, is still unselected. | 2026-12-20 |
| D-76 | Pass criteria for the two verification-gate pilots (decision 11 of 19 Dec) | **Add a false-alarm cap and an adjudicator** (recommended). A pilot passes when the gate misses nothing Stacie's hand check catches, **and** wrongly flags no more than a stated share of items, **and** a third person adjudicates every gate/Stacie disagreement. **The cap's value is not yet ruled** (the question gave 10% as an example only). | 2026-12-20 |

### D-65 step 1 measured: the three synthetic cases on each tip (2026-12-20)

Run through each checkout's `dociq.ingest.extract.extract()` with the repository venv, on inputs
generated by the probe (no client data): a `.docx` with paragraph "Forecast", a one-cell table
"14 days", paragraph "Actual"; an `.xlsx` with 7 in B1 and `=B1*2` in C1 and no stored value; two
one-page PDFs carrying two lines of text layer and one picture reading "NOTICE OF DELAY / COMPLETION
LATE 14 DAYS", the picture covering about 16% of the page in one and about 36% in the other.
One fixture per case. This is not D-61's blind fidelity test, which still needs an independent
reviewer and 20–30 examples.

| case | `build/sprint-5` (code as at `46d36f6`) | `sprint-5-d51` `4105aac` | `sprint-5-excel` `cf327a1` | `sprint-5-word` `9d05238` |
|---|---|---|---|---|
| Word order | Forecast / Actual / 14 days (wrong) | wrong | wrong | **Forecast / 14 days / Actual** |
| Excel formula, no stored value | `Delay 7`, formula lost, no note | lost | **`=B1*2` shown in place, with a note** | lost |
| PDF, picture ~36%, default options | MIXED, notice read | NATIVE, notice skipped, **note says unread** (D-51 default) | MIXED, read | MIXED, read |
| PDF, picture ~36%, OCR off | NATIVE, note says unread | note says unread | note | note |
| **PDF, picture ~16%, any options** | **NATIVE, notice lost, no note** | **lost, no note, even with image reading on** | **lost, no note** | **lost, no note** |

Every case on every checkout returned status FULL with every page KEEP.

**New finding, not in the register before this date:** a page with a text layer beside pictures
covering under 25% of the page (`PHOTO_MIN_IMAGE_AREA_SHARE`) is NATIVE, its pictures are never read
and nothing says so. D-48 and D-58 measured and disclosed only the pages at 25% or more (3,573, later
3,579). Reachable on any text page carrying a pasted notice, a stamp, a signature block or a small
chart. Corpus exposure is **not measured**. Under D-61's rule (any silent material loss blocks that
route), this blocks shipping extracted PDF text until it is fixed or disclosed.

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-77 | Pictures under 25% of a text page (the D-65 step 1 finding above) | **Read them in the D-60 rebuild.** Region OCR reads every picture on a page that has a text layer, regardless of its size; D-60's whole-page fallback applies when any draw is left uncovered. `PHOTO_MIN_IMAGE_AREA_SHARE` stops deciding whether a picture is read (Tier 3's page labelling may keep it). Chosen over the recommended disclose-now-and-count-exposure, counting exposure before deciding, and accepting it as a known limitation. **Accepted with it:** the added OCR time is not measured, and every page that carries any picture beside its text now changes text, run identity and recognition fingerprint, so it needs a migration decision and behaviour tests under the scope-change process. D-68's "read by default" for intake then reads these too. | 2026-12-20 |

| D-78 | Speed for the rebuild, after Alex asked whether a different language would make the app faster | **Keep Python; reuse unchanged files' extraction, profile, and trial GPU OCR.** Reuse a file's extraction when its SHA-256 is unchanged since the last run; profile one real run and target what it shows; trial onnxruntime's DirectML provider so OCR runs on the GPU, measured against the CPU path before it is adopted. No language change. Basis for the ruling: OCR is nearly all of the added run time (D-51: 3.44x with image reading on; D-19: 5.74 s per scanned page; last full run 103 minutes on 16 threads), and the OCR and PDF engines (onnxruntime, PyMuPDF) are already compiled code. Chosen over the recommended caching-and-profiling only, native hot spots only, and a full rewrite in another language. **Not authorized by this ruling:** installing or bundling the DirectML package is a dependency change and needs Alex's explicit approval when the trial starts. Reusing extraction across runs touches run identity and needs a migration decision. | 2026-12-20 |

| D-79 | The open choices in the report-QC procedure draft (`docs/verification/report_qc_procedure_DRAFT_2026-12-20.md`) and D-76's cap | Five answers. **(a) No backups:** Stacie and Alex have no named backup; a report waits when either is away (chosen over the recommended per-matter backups, fixed firm-wide backups, and a backup for Stacie only). **(b) Log deletion:** the whole log is deleted at issue as D-63 says, but **suspended while a litigation hold or counsel's preservation instruction covers the matter**; the PM confirms none applies before deleting (recommended). **(c) Sampled audit:** a second person rechecks 60 randomly drawn rows already marked pass and reports what was found, e.g. "0 of 60, 95% upper bound about 4.9%" (recommended). **(d) D-76's false-alarm cap: 10% of checked items** (recommended). **(e) QC time:** a new dedicated BQE activity code, added by Alex in BQE, separate from `REPORT:PROOF` (chosen over the recommended `REPORT:PROOF` with a memo tag). The procedure itself stays a draft until Alex adopts it. | 2026-12-20 |

| D-80 | What an exact copy removed under D-70 looks like in the output | **Listed in the index, not extracted** (recommended). The copy keeps its own Doc ID row with status `Duplicate of <kept Doc ID>`; it gets no clean text and no `sources.json` entry; its pages are counted as removed by the tool, a separate figure from expert-approved drops (D-14's locked row). Chosen over removing the copy from the index too, and over extracting it and leaving it out of the upload package only. **Decided by the build, not ruled by Alex:** which copy is kept: an LI-numbered copy before a `DIQ-` one, then the lowest LI number, then path order. The removal applies to copies found in one run; because Stacie's matter folder holds every intake folder, a copy of a file from an earlier batch is found in the same run. **Built 2026-12-22 as an unreviewed checkpoint, `7c2e6bc` on `build/reuse-1` (A-35).** Gates on that commit: 1,694 passed, 1 skipped and 1 failed of 1,696 (three parts that together equal the whole suite), self-test 79 PASS, compileall OK. The failure was a test line that counted the tool's row as the expert's; the next commit on the branch corrects the test, no product code changed, and that test file then passed whole (48 of 48). The full suite was not rerun on that later commit. Fourteen deliberate breakages were each caught. Also decided by the build: identical bytes that were read differently are both kept with a warning, empty files are never copies of each other, and a container stays while any of its members stays. A copy is still read before it is removed, so this saves no reading time. | 2026-12-20 |
| D-81 | Requested against received (decision 16 of 19 Dec) | **An optional expected-items sheet** (recommended). Stacie may supply a simple Excel or CSV list of expected items (a description, and optionally a file name or record number); the intake digest matches what it can and lists the rest as outstanding. With no sheet the digest says the check was not run. Chosen over Stacie typing her own result into the digest, and over leaving it out of the first release. | 2026-12-20 |
| D-82 | Record number, document date and type token from client filenames (work item C) | **AI reads every filename.** A Claude skill outside DocIQ fills the three values per file after the run, each marked "AI, unverified" until a person checks it; reruns may differ. DocIQ carries the three columns empty. The repeated-record-number flag depends on those values, so the skill computes it, not DocIQ. Alex proposed AI for this; chosen over AI drafting a per-matter pattern that DocIQ applies deterministically (recommended), and both combined. S-11 (no API key in DocIQ's core) stands. | 2026-12-20 |

| D-83 | Clean-text format, after Alex asked whether Markdown would parse better and keep tables and data sets intact | **TXT plus cell-addressed tables** (recommended). `clean_text/<doc_id>.txt` stays the citation record: verbatim source characters, original page markers, unchanged marker format (D-18; Expert Assist parses it). Each table and worksheet is also written to a CSV in which every value carries its sheet or table, row and column, and the TXT points to that file from the place the table sits. No Markdown output. Chosen over adding a Markdown reading copy, switching to Markdown, and no change. Basis: Markdown gives meaning to characters the record contains (`*`, `_`, `#`, `\|`, a line starting "1."), so writing it means escaping or altering source text that S-23's exact-match check relies on; Markdown tables cannot express merged or multi-line cells; and S-09 needs a figure's row and column context, which a cell address keeps and a wrapped TSV or Markdown table loses. On one synthetic 40-row, 7-column schedule table, Markdown had 21% more characters than TSV (3,928 vs 3,242) and 5% more pre-tokens (1,665 vs 1,581), by DocIQ's uncalibrated estimator, not a tokenizer. **Needs:** an amendment (new artifact; adds to the `sources.json` map), and it touches every table extractor, so each is held by a source-grounded test. | 2026-12-20 |
| D-84 | Making pictures in documents findable by keyword (embedded images and photo files) | **A local vision model inside DocIQ writes a short description of each image** (Alex's choice; the recommended option was a Claude skill outside DocIQ, and the other options were OCR-and-metadata only, and not now). **This amends D-72 for image descriptions only**: every other interpretive field stays with the skill. S-11 is not affected (no API key; the model runs on the machine). Rules carried over from the discussion: a description is a finding aid, never evidence. It is not written into `clean_text/`, is labelled as model-written with the model name and weights hash, and points to the Doc ID, page and image so the expert cites the page. Each image is described once per SHA-256. DocIQ also records the image's OCR text and photo metadata (date taken, camera, GPS if present). **Still to decide, one at a time:** the model and its install (needs Alex's dependency approval), whether the descriptions sit inside or outside the byte-identical claim, and the run-time budget, which is UNKNOWN until measured on a sample. | 2026-12-20 |
| D-85 | Which local vision model D-84 uses | **Moondream2 (revision 2025-01-09, Apache-2.0), as a finding aid** (recommended). Chosen over adding Florence-2 OCR, a closed-matter trial first, and dropping descriptions. Basis: `docs/verification/vlm_trial_2026-12-20.md` (25 non-client images, author's reading, not independent): most useful descriptions, 1.42 s median per image and 4,489 MB peak on the RTX 5000 Ada laptop GPU, identical text on repeat. It invents precise details ("August 15, 1956" for "AUGUST 1956"), so dates and figures in a description are never used as the document's date or as data, and exact text in an image comes from DocIQ's OCR. **Still to decide:** inside or outside the byte-identical claim; installing PyTorch and the weights into DocIQ (dependency approval); and what happens on a machine without a GPU (CPU speed not measured). | 2026-12-20 |
| D-86 | Whether D-84's image descriptions sit inside the byte-identical claim | **Outside** (recommended). Declared EXCLUDED in the manifest, as the intake digest is (A-27), so `corpus_sha256` never depends on a GPU. Each row records the model, its weights hash and the machine that wrote it. Chosen over CPU-only inside the claim and a two-machine test first. Basis: 25/25 repeats were identical on one machine, but repeatability across graphics cards and drivers was not tested. | 2026-12-20 |
| D-87 | How D-84's model is packaged | **Into DocIQ's own venv** (Alex's choice; the recommended option was a separate optional add-on, and the other was deciding after a CPU test). This is also the dependency approval for: torch 2.9.1+cu126, transformers 4.49.0, accelerate, pyvips, pyvips-binary and einops (einops added the same day: Moondream2's own code imports it and the dry run missed it), plus what they pull in. A dry run on 2026-12-20 showed only new packages, no upgrade or downgrade of anything already installed. Accepted consequences: every install grows by roughly 7 GB (about 3 GB of libraries, 3.7 GB of weights); the core now carries AI libraries. Carried rules: the weights ship with DocIQ and are loaded offline, never fetched at run time (the same reasoning as Principle 4); DocIQ still runs, and says so, when the libraries, the weights or a GPU are missing. CPU speed is still unmeasured. | 2026-12-20 |
| D-88 | What D-84 does on a machine with no usable GPU | **Ask the operator, with an estimate** (Alex's choice; the recommended option was to skip and say so, and the other was always running on CPU). Before describing, DocIQ shows the number of images to describe and the estimated time on this machine, and the operator chooses to run or skip. Whichever is chosen is recorded in the processing log and the digest. Basis: CPU median 79.5 s per image against about 2 s on the GPU (`docs/verification/vlm_trial_2026-12-20.md`); about 22 hours per 1,000 images on CPU. Open detail: the estimate is computed from images actually timed on that machine during the run, never from this laptop's figure. | 2026-12-20 |
| D-89 | How the D-85 model reaches each operator's PC | **Inside the DocIQ installer** (Alex's choice; the recommended option was a separate checksummed model pack copied once per PC, and the other was downloading on first use). The build copies the two cached revisions the model needs (2025-01-09, the model; 2024-08-26, the tokenizer its own code asks for) out of the build machine's hub cache, never from the network, and refuses to build unless `model.safetensors` hashes to the pinned SHA-256 `23e2e649...49ea8bb`. The loader refuses any other weights. The build runs `DocumentIQ-cli.exe --describe-probe`, which describes a drawn picture with the shipped copy under the network guard, with every Hugging Face fallback folder pointed at an empty one. Accepted consequence: every installer grows by the 3.85 GB weights file plus torch and its CUDA libraries, even when the model has not changed. | 2026-12-20 |
| D-90 | A native crash while the picture model loaded (open finding) | **Record it and watch** (Alex's choice; the recommended option was to run the model in its own helper process so a crash cannot close DocIQ, and the other was moving the real-model test out of the main suite). Evidence: on `build/images-1` at `74884bb`, 1 of 5 full pytest runs on 2026-12-20 ended in a Windows access violation inside `safetensors.torch.load_file` (`torch/storage.py` `__getitem__`) during `test_real_model_describes_a_picture`; the rerun on the unchanged commit passed (1,616 passed, 1 skipped), and the test passed 3 of 3 runs alone. Cause not established. Consequence accepted for now: the model loads inside DocIQ's process, so the same crash in a real run would close DocIQ mid-run and that run would have to be redone. Reopen if it happens again in any test run or on a real matter. **It happened again, so this is reopened, 2026-12-21:** two of the partial pytest runs on the uncommitted D-60 rebuild ended in a Windows access violation inside the OCR libraries, not the picture model: once in NumPy arithmetic in `rapidocr_onnxruntime` (`ch_ppocr_v3_det/utils.py` line 75, during `test_many_small_pictures_that_add_up_are_skip_noted_and_read`), once inside ONNX Runtime's `run` (during `test_a_short_wide_picture_of_two_lines_is_read_as_two_lines`). Not reproduced: the second run's tests in the same order passed that point, and loops of the old and new extractor side by side ran without a crash. The machine was also running other sessions' test suites. Cause not established. Same consequence: OCR runs inside DocIQ's process, so such a crash would close DocIQ mid-run. No new ruling yet. **Ruled again 2026-12-22: see D-95.** | 2026-12-20 |
| D-91 | Where the D-83 table CSVs are listed (amends D-83's "adds to the `sources.json` map") | **A separate `tables.json`** (Alex's choice, the recommended option; the others were nesting entries in `sources.json` and listing nothing). `sources.json` stays `{Doc ID: clean-text path}`, unchanged, because the Expert Assist workbook builder reads it in exactly that shape and checks every quote against those text files; table CSVs in that map would hand it files that are not clean text. `tables.json` maps each Doc ID that has at least one table to its CSV and sits inside the byte-identical claim beside `sources.json`. | 2026-12-20 |
| D-92 | The UI overhaul and port Alex asked for on 2026-12-21 ("Once we finish the functionality I want to overhaul the UI and port the app over to WinFS") | **WinUI 3, after the functionality is finished.** WinFS was a cancelled Microsoft file-storage system, so Alex was asked which toolkit was meant and chose WinUI 3 over the recommended redesign in Qt (PySide6), WPF and WinForms. The Python engine stays (D-78): the screens are rewritten in C# and talk to the engine through a new bridge. **Accepted with it:** a new UI test suite and a second toolchain in the installer. **Not authorized by this ruling:** installing the .NET SDK or the Windows App SDK, which needs Alex's explicit approval when the work starts. Not yet decided: the bridge's design, the visual design, and which functionality must be finished first. Until then the Qt screens get only what new functionality needs. | 2026-12-21 |
| D-93 | When text saved from an earlier run may be reused (the migration decision D-78 left open) | **Any reading change stops reuse** (recommended). Saved text carries an automatic fingerprint of the reading code, its libraries, the OCR model and the reading settings; if any differ, every file is re-read. Chosen over a version number raised by hand, asking the operator at each run, and never reusing across versions. **Accepted with it:** the first run after such an update is full length. **Decided by the build, not ruled by Alex:** the saved text lives in the matter's output folder under `.dociq/`, holds only the files in the latest completed run, and is reused for a file at the same path with the same SHA-256; a moved or renamed file is re-read. | 2026-12-21 |
| D-94 | Section approvals given before the D-60/D-77 rebuild (the migration decision D-77 calls for) | **Refuse, review again** (recommended). The recognition fingerprint moves v2 to v3, so every earlier approval is refused once with a warning and the operator reviews it again. Chosen over keeping an approval whose pages are unchanged, and over keeping all of them with a warning. Built in `9206103`. | 2026-12-22 |
| D-95 | OCR crashes that close the app (D-90, reopened) | **Run OCR in a helper process** (recommended). A crash ends only the helper; DocIQ restarts it, reads that file again, and marks the file if it fails twice. Chosen over looking for the cause first, keeping "record it and watch", and limiting OCR to one at a time. It contains the crash and does not explain it: the cause is still not established, and the effect on speed must be measured. The question put to Alex covered OCR only, so the picture model's process is not ruled here. Not yet built. | 2026-12-22 |

**Correction to D-69's accepted consequence (2026-12-20).** It says a replaced file keeps its number "and
nothing flags it". That overstates it: when the previous run's issued-ID ledger is in the output folder,
`detect_renumbering` (`docid/reconcile.py`) reports `id-reused` in the run's warnings and log whenever an
identifier now names different content. What D-69 accepts is narrower: the warning is in the run log, not
on the citation, and it is absent when the previous ledger is not there.

**Status: ruled, recorded, nothing built.** Open with Alex: the Synology backup method (asked of Stacie),
the closed matter for D-64, D-75's dataset (2), the name of the new BQE QC code (D-79), adopting the
QC procedure draft, and making both repositories private (working in them while public is permitted,
2026-12-20).

## D-60 — region OCR reads a page only when it accounts for every picture; otherwise the whole page is read (2026-09-23)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-60 | How D-51's picture reading ends, after the standing non-convergence rule tripped a second time on it | **Whole-page fallback by construction.** Region OCR is used on a page only when every image draw's area is covered by regions it actually read. When any draw is left uncovered for any reason (the region cap, the size floor, a draw it cannot measure, a band edge, a fill it does not recognize, an OCR error), the page is OCR'd whole, as a scan is, and a note says so. A new way of drawing a picture then costs reading time, never evidence. Review round 4's seven findings are fixed on top, the loosened exact-count tests are restored, and the package is reviewed again as D-58 rules. Ruled by Alex (the recommended option) over two alternatives: fix the seven one by one and review again; and fix the seven and close without a further review, recording any remainder as known limitations. | 2026-09-23 |

**What the ruling was made on.** D-51 review round 4 (on `4105aac`, after D-58's build) confirmed 0 A and
7 B. The B counts by round were 5, 2, 5 (with 1 A), then 7. Each round found another way region OCR drops
or miscounts part of a picture. Round 4's seven: regions dropped by the 24-region cap or the 8-pixel floor
reported as OCR failures, with no page named, and a floor-only page raising the dead-engine alarm; a scan
stored as touching horizontal bands losing every line that crosses a band edge while the D-58 note says
nothing is left out; a region-OCR exception filed as a permanent loss and never retried, where whole-page
OCR retries; `IMAGE_TEXT_MAY_REPEAT` firing on a caption below a chart (the word box, not the ink) and per
page rather than per region; a stencil-mask scan filled with a shading or tiling pattern unmeasured and
unread with no note (a regression against `0a29e30`); exact-count tests loosened to `>= 1`, so a mutant
that reads every region twice passes; and four new behaviours no test holds.

**Status: built 2026-12-22 as an unreviewed checkpoint, `9206103` on `build/sprint-5-d51`**, together with
D-77. Reviewed the same day by a fresh Claude reviewer, **not clean** (below); nothing is merged. Gates on that commit: pytest 1,644 passed and 1 skipped of 1,645 collected (run in three parts that together equal the whole suite), self-test 79 PASS, compileall and the amendment check OK.
Fourteen deliberate breakages, one per behavior, were each caught by a named test in scratch copies.
The added OCR time is not measured, on the generated fixtures or on a real matter. The build also reads
pictures in annotations and soft masks, and marks a picture MuPDF cannot load as missing evidence. Known
limits are listed under A-24, "Bounds, disclosed". *(Withdrawn: "Status: ruled, not yet built. D-51 fix
round 4 builds it on `build/sprint-5-d51`.")*

**Review of `9206103` (2026-12-22), the first of D-65's two rounds:** 3 A, 5 B, 5 C. The reviewer's report is
kept unedited in `docs/reviews/picture-reading_2026-12-22_claude-reviewer.md`. Its hand-back message, sent after
that file was saved, corrects a few phrases (which picture sizes were run in A2, the type sizes in C2, the
4105aac claim in B5) and changes no finding or severity. All seven of round 4's findings are fixed on the
inputs that raised them; the reviewer matched the seventh by reading only.

*Implementer's response, separate from the report.* I re-ran the reviewer's own scripts for the A findings and
got the same results: A1 (a scan stored as a Type 3 font glyph is lost with no note), A2 (a picture that cannot
be decoded is reported as "read and contained no text"; the bad-header JPEG, the garbage CCITT scan and the
short-stamp case were re-run, the others were not), and A3 (when pypdf and MuPDF count pages differently, words
and Bates stamps land on the wrong page and the last scan is lost). All three were there before this build. I
accept them. How often any of them occurs in a real production is not measured. The B and C findings are not
yet checked by the implementer. No fix is built.

## D-59 — the Bates zone skips the Word deletion list by position, not by what a line says (2026-09-23)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-59 | How the Bates zone leaves out the deletion list D-56 adds to a Word page, after Word review round 3 found the skip steered by text any document can type | **A contract field, in A-25.** `PageRecord` gains a span naming the lines the Word reader wrote as its deletion list, set by that reader only, in the manner of D-49's `image_line_span`. The Bates zone skips exactly those lines and no others, so no line is skipped because of what it says. The field is added under the A-25 amendment this sprint already owes (D-51), not a new one. Ruled by Alex (the recommended option) over two alternatives: keep the text match and record it as a known limitation; and apply the skip only to pages of `.docx` documents, with no new field. | 2026-09-23 |

**What the ruling was made on.** Word fix round 2 (`2671947`) made `BatesZone.slice_lines` skip every
line starting `[deleted by `, for every document type. Review round 3 confirmed this as a B finding: a
PDF, email, OCR'd or text page whose own text starts a line that way loses the line from its Bates
zone, which can shift the locator on a page with no stamp or refuse a real footer stamp. Fix round 3
(`347df32`) stopped on it because the structural fix is a contract field. It found the other route the
brief offered, keeping the list out of the zone's reach, impossible: a Word document is one synthetic
page, normalization collapses blank lines, and a page shorter than the zone's 3-line head plus 8-line
tail has no line outside it. Every zone reader (`detect_candidates`, `zone_has_candidate` for footer
re-OCR selection, `_zone_stamp`, `_zone_near_miss`) goes through `slice_lines`, so all of them change
together.

**Status: ruled, not yet built.** Word fix round 4 builds it on `build/sprint-5-word`; the A-25 flip at
merge carries it.

## D-58 — region OCR may read typed text twice; it must never lose it (2026-09-14)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-58 | What to do when typed text lies on top of a picture that region OCR reads, after the standing non-convergence rule tripped on the picture-reading code | **Remove the text-layer mask and disclose the duplication.** Region OCR reads the whole image region again, so typed text lying on a picture can appear twice in a page's text (once from the text layer, once from OCR); that loses no evidence. The claim that region OCR makes duplication "impossible by construction" (D-48, "What shipped") is withdrawn wherever it is asserted, and duplication is recorded as a known limitation with its corpus exposure. The rest of D-51's second fix round stays: every image draw counted and inline images seen. The silent-loss findings that do not involve the mask (an image whose geometry cannot be measured, image regions past the 24-region cap) are fixed, and the package is reviewed again as D-55 rules. Ruled by Alex (the recommended option) over two alternatives: keep the mask and make it precise (each glyph's rotated shape, never invisible OCR text, a note when masking removes picture content), then review again; and mask only invisible OCR text layers, with a separate check for a garbled one. | 2026-09-14 |

**What the ruling was made on.** D-51's second review found typed text over a picture read twice
(searchable scans, letters on full-page stationery, a stamped scan), contradicting D-48's claim; D-54
had brought such pages into the default run. The second fix round (`61baefd`) masked the text layer's
word boxes out of the rendering before OCR. The third review (on `61baefd`) confirmed 1 A and 4 B: a
diagonal text-layer watermark over a scan is masked as axis-aligned word boxes covering about 22% of
the page, so the scan read 1 of 17 lines where `0a29e30` read 8, with no marker; a garbled invisible
OCR layer over a legible scan masked every scanned word and the page was reported as an image that
"contained no text"; an image whose geometry cannot be interpreted is now silently NATIVE where it
used to carry `M_IMAGE_UNREAD`; image regions past the 24-region cap drop without a marker whenever
another region reads (predating the package); and six mutants of the mask and image-count logic pass
every non-GUI test. Corpus exposure of the overlap (the census under D-54): 379 MIXED pages have 90%
or more of their text-layer word area inside image regions, and 2,403 have none. The standing rule
tripped because rounds 2 and 3 on this code each found a new case of one class: picture content
duplicated or lost by region OCR.

**Status: built on `build/sprint-5-d51` at `4105aac`, not yet merged, under review.** The line that stood
here read "ruled, not yet built", which was true when written.

**What the build did, and what it measured (counts only, no OCR, validated counter, 2026-09-14).** The
mask is gone and region OCR reads image regions whole. Duplication is disclosed by an unmarked document
note (`IMAGE_TEXT_MAY_REPEAT`) naming each MIXED page where a text-layer word overlaps an image region
that was read and yielded text; the setup screen's help text says the same. The non-mask silent losses
are marked: a page whose image geometry cannot be interpreted carries `M_IMAGE_UNMEASURED`, and image
regions dropped by the 24-region cap, the 8-pixel floor or an OCR exception are counted on the page even
when another region read. What counts as a draw was corrected at the same time: soft-mask images are not
draws, tiling patterns count the area they fill, and every draw is clipped to the page. Over the
acceptance corpus (298 PDFs, 17,732 pages, zero read errors), after the counter first reproduced the
previous figures:

| measure | before this build (`61baefd`) | after |
|---|---|---|
| MIXED pages | 3,574 | **3,579** (+5, none lost; all 5 paint images through tiling patterns) |
| MIXED documents | 290 | 290 |
| pages at image share 0.90 or more | 433 | 433, in 33 documents |
| pages whose share changed | | 425 |

Upper bounds, since whether OCR yields text is not known without running it: the duplication note can
fire on 427 scan pages plus 709 other MIXED pages, in 106 documents; on a reading run 77 pages in 58
documents exceed the 24-region cap and 10 more have only regions under 8 pixels unread (none of them
scans, so a default run is unaffected). No corpus page is unmeasurable. The time region OCR costs is
unchanged from A-24's measurement; the geometry pass's own time on the corpus is not separately timed.

## D-57 — the Word package follows D-55: fix and review until a round finds nothing serious (2026-09-14)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-57 | How the Word fidelity package ends, after the standing non-convergence rule tripped on it too | **The same as D-55.** Fix review round 2's six confirmed findings and build D-56 in the same round, then review again, alternating until a review round confirms no finding of A or B severity. Ruled by Alex (the recommended option) over two alternatives: fix the six and D-56 and close without a further review, recording the rest as known limitations; and merge the package as it stands with the six recorded as open defects for a later Word round. | 2026-09-14 |

**What the ruling was made on.** Review round 1 on `be064ac` confirmed 2 A and 5 B findings, fixed in
`5f6588f`. Review round 2 on `5f6588f` confirmed 0 A and 6 B, several of them new cases of round 1's
classes: footnotes, endnotes, comments and settings still located by fixed part name rather than
through the main part's relationships (round 1 found the main part hard-coded), so a validly built
file loses their text silently; a VML watermark's text dropped with no note, and a Symbol-font `w:sym`
deleted in place so the figures either side run together, both constructs silently lost (round 1
found others); stored names of archive members and email attachments containing a colon or a DOS
device stem replaced with no record of the original; python-docx's rejection message carrying a
memory address into hashed output, so two runs of one file differ; and six disclosure notes the fix
round added that no test holds. Context: the package reads every Word file in the corpus and the 289
documents embedded in them.

**Status: ruled, in progress.** Word's fix round 2 is next.

## D-56 — a Word file's tracked deletions are listed after its body (2026-09-14)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-56 | How text deleted under Word's tracked changes appears (Word spec part 8, left open for Alex) | **Listed after the body.** The page body stays the document as it reads with its tracked changes accepted (insertions kept, deletions and moved-from text left out). Each deleted passage is then listed after the body, the way comments are: `[deleted by <author>] <text>`, with no change dates, so a date inside deleted text cannot become the document's first date unless the body carries none. Ruled by Alex over two alternatives: deleted text shown in place inside a marker (closest to Word's redline view, but a deleted date or stamp-like number sits in running text where date and stamp detection read it as the document's own), and keeping the build as it stands (final text only, with a marked note counting the deletions, so what was deleted never reaches the output). | 2026-09-14 |

**What the ruling was made on.** None of the 53 acceptance-corpus `.docx` files carries a tracked
change (the Word spec's census), so the ruling governs future matters only and no corpus figure
moves. Before it, the Word package omitted deleted and moved-from text and disclosed only a count
under `M_WORD_TRACKED_DELETION`. The ruling does not say where moved-from text goes when its
moved-to copy is already in the body, or whether the count note stays once the text is listed:
the build decides both and says so in the package's register entry.

**Status: ruled, not yet built.** Built in the Word package's next fix round.

## D-55 — the spreadsheet package keeps fixing and reviewing until a round finds nothing serious (2026-09-14)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-55 | How the spreadsheet fidelity package ends, after the standing non-convergence rule tripped | **Fix and hunt again.** Fix round 2's nine confirmed findings, then run a third full adversarial review, and keep alternating fix and review until a review round confirms no finding of A or B severity. Ruled by Alex over three alternatives: fix the nine and close the package without a third review, recording the rest as known limitations and measuring the embedded corpus workbooks after merge (recommended); fix only the two defects round 1's fixes introduced and record the other seven; and defer the spreadsheet branch until after D-52 while D-51 and the Word package merge. | 2026-09-14 |

**What the ruling was made on.** The standing rule (two consecutive hunts on one subsystem each
finding new siblings of one defect class: stop and bring a descope or defer decision) tripped on the
spreadsheet extractor. The class: a cell's value, or a construct, lost or misrendered without a word.
Review round 1 on `32a605f` confirmed 2 A and 8 B findings, all fixed in `5bbbd13`. Review round 2 on
`5bbbd13` confirmed 0 A and 9 B. Two of the nine were introduced by round 1's fixes: `reset_dimensions`
drops a cell written after a later column in its row, and wrapped-date detection keys on the file's
extension rather than the reader that produced the page. The others are round-1 siblings not closed:
time formats holding 24 hours or more render as invented 1900/1904 dates; `.xls` comments, hyperlinks
and print headers are still dropped; read failures that a second read recovers are marked FINAL, so
the walker never retries them; the sheet-list fallback path and the `.xls` formatting fallback each
reintroduce an A1/A2 defect; hidden-sheet notes claim content was read that was not; and no test holds
the streamed read's memory bound. Context that raised the stakes: spreadsheets have no top-level files
in the acceptance corpus, but D-50 now recovers the 138 workbooks (132 `.xlsx`, 6 `.xlsm`) embedded in
its Word files, and those reach this extractor. **Correction:** the question as put to Alex, and its
recommended option, said 144 workbooks, adding the 6 `.xlsm` to 138 a second time. The figure is 138
(D-50's census; the Word build spec counts 132 and 6).

**Status: ruled, in progress.** Round 2's fix round is next.

## D-54 — the quick pass still reads a scan that carries a typed stamp (2026-09-14)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-54 | What D-51's quick pass does with a fully scanned page whose text layer is only a stamp | **Read it.** A page whose image content covers nearly the whole page is treated as a scan and read even when the run skips images on text pages; only images beside real typed content are skipped. The coverage threshold is proposed at 90% and must be stated in code, tested at its boundary, and its corpus exposure counted during the build. Ruled by Alex over two alternatives: keep skipping such pages and name stamped or endorsed scans in the setup screen's help text (no extra reading time), and counting on the acceptance corpus how many of the 3,573 MIXED pages are near-full-page images before deciding. | 2026-09-14 |

**What the ruling was made on.** The adversarial review of D-51's build (`8e1b533` on
`build/sprint-5-d51`) built a page holding a full-page scan plus a 52-character text-layer
endorsement. With the default setting the page came out NATIVE, its text the endorsement alone, with
the skip note; with reading on it came out MIXED with the scan's words. The cause is two thresholds
working together: a text layer of 40 characters or more (`_NATIVE_TEXT_FLOOR`) keeps a page off
whole-page OCR, and an image covering 25% or more makes it MIXED, which D-51 then skips. The same
scan with no stamp, or a stamp under 40 characters, is OCR'd whole and read. So a stamp decided
whether a page was read, the defect D-48 recorded for protective-order legends, returned under
D-51's default and disclosed rather than silent. The finding was rated C and not independently
re-verified; the mechanism was checked against the code before the question was put.

**Status: ruled, not yet built.** It is built in D-51's review-fix round, before D-51 merges.

**Measured the same day: what the threshold reaches on the acceptance corpus** (counts only; a
delegated census, no OCR run). The counter called the product's own `_page_image_share`,
`_NATIVE_TEXT_FLOOR` and `PHOTO_MIN_IMAGE_AREA_SHARE` and was validated first on eight built pages
with known answers (text 39 and 40 characters; image share 0.20, 0.30, 0.89, 0.91; four images
summing to 0.92), all matched. Over the corpus it read all 298 PDFs with zero read errors and
reproduced D-48's figures exactly (17,732 pages; 3,573 MIXED pages in 290 documents), which is
what establishes it counted the same thing.

| MIXED pages by image share | pages |
|---|---|
| 0.90 or more (read under D-54 even in the quick pass) | **406**, in 31 documents |
| 0.95 or more | 390 |
| 0.80 or more | 419 |
| 0.85 to under 0.90 | 5 |

The distribution is bimodal: 3,081 MIXED pages sit between 0.25 and 0.65, and 390 at 0.95 or
above, so the result does not depend closely on where between 0.80 and 0.95 the line is drawn.
**Remeasured the same day, after a change to how images are counted.** D-51's second review found
that `_page_image_share` measured each image at its first placement only (an image drawn twice, a
thumbnail plus a full-page copy, counted once at thumbnail size) and did not see inline images at all
(a defect since `4092f76`, 2026-08-17). The fix counts every draw. The same validated census, run on
that fix's own `extract.py`, first reproduced the figures above under the old count exactly, then gave
under the new count: **3,574 MIXED pages (+1) and 433 pages at 0.90 or more, in 33 documents (+27
pages, +2 documents)**; none dropped below either threshold, and the share changed on 737 pages in 153
documents. The table above is the old count and is kept as the first measurement. The same
fix masked the text layer's word boxes out before recognition, to make the claim under D-48's "What
shipped" true; **that mask lost scan content and was removed under D-58** (see D-58, where the claim
is withdrawn). Overlap of text layer with image regions on the corpus's MIXED pages, measured then:
none on 2,403; under 10% on 706; 10% to under 50% on 59; 50% to under 90% on 27; 90% or more on 379,
of which 375 are at image share 0.90 or more and almost all carry visible text, so the exposure is
typed text over images rather than searchable scans. **Correction:** the ruling's evidence paragraph above says the
review's page carried a 52-character endorsement; the fixture's stamp measures 53 characters.

**The recognition fingerprint's version was not moved for the new count.** Tier 3 reads the image
share, and the new count changes it on 737 corpus pages (one crosses the 25% line). The version is
reserved for what the code reads, so this is the kind of change it records; it stays `v2` because `v2`
itself was introduced on this unreleased branch (A-24) and no approval has been persisted under it
(no person has driven the product, D-46), the precedent by which A-25 was folded into contract 2.3.0.
Decided by the main session, not ruled by Alex.

**Not measured:** the reading time those 406 pages add to a quick pass. Scaling A-24's timed
7.14 s per MIXED page gives about 48 minutes of serial extraction, a projection from a
12-document sample, reduced by parallel extraction by an unmeasured amount.

## D-53 — Sprint 5's first increment: extraction fidelity and the review documents (ruled 2026-09-10, recorded 2026-09-11)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-53 | What Sprint 5 builds first, under D-46 | **Increment 1: fix extraction fidelity and commit the review documents.** Fix the three extraction defects the fidelity sweep confirmed (a PDF page that is both a text layer and an image, Word reading order, an Excel formula with no stored value) together with whatever the class sweep surfaces, each held by a regression test grounded in a source file; commit the three 2026-09-09 review documents so the scope work stops being untracked; add the project `CLAUDE.md` and current-scope index that G-01..G-03 flag. Alex's own drive of the packaged `.exe` stays the D-46 closer. Ruled by Alex over three alternatives: the fidelity fixes only, with no document commits and no governance work; starting the restructure (Increment 2: durable evidence collection, typed source locators and the returned-citation verifier), much larger and built on extractors that lose content; and standing down until he has driven the `.exe`. | 2026-09-10 |

**Recorded late, and cited under a number it never had.** The ruling was made and acted on on
2026-09-10: the review documents in `67054d0`, the entry point and banners in `58495f2`, and the PDF
defect as A-24. No entry was written. The three banners committed in `58495f2`
(`docs/architecture.md`, `docs/HANDOFF.md`, `docs/contracts/pagemodel_freeze.md`) cite it as
"D-48", a number that went to the MIXED-page ruling later that day. They are corrected to D-53 in the
commit that records this entry, together with four statements of the contract version that A-24 had
made stale: two in `CLAUDE.md` and one in each of the freeze and architecture banners said 2.2.0.
Each now points at `CONTRACT_VERSION` instead of carrying a copy.

**What the increment grew into.** The Word defect became the Word fidelity package, which now also
recovers embedded documents (D-50). The Excel defect became the spreadsheet package. A-24's measured
runtime produced D-51, and D-52 follows the three.

## D-52 — next after Word, spreadsheets and D-51: make losses visible on screen (2026-09-11)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-52 | What Sprint 5 takes on after the Word package, the spreadsheet package and D-51 | **The disclosure channel: make what a run could not read visible on the screen, the index and the summary.** Every silent-loss fix this sprint reports its losses only as document notes in `processing_log.json`: A-24's unread images, the Word extractor's unread parts, D-50's embedded objects that would not open, the spreadsheet notes, and D-51's skipped pages. The screen, the index and the summary still say FULL. Ruled by Alex over OCR review integrity (a confirmed high-severity finding, next in line), the email and other launch formats, and PowerPoint. | 2026-09-11 |

**Status: ruled, not started.** Carried in from D-51's build: a page skipped by D-51's setting is
counted under `M_IMAGE_UNREAD`, with its reason in the note's text. How the screen separates content
not read by choice from content lost to a failure is this package's decision, not D-51's.

## D-51 — a run can skip reading the images on pages that have a text layer (2026-09-11)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-51 | What to do about A-24's runtime cost before Alex drives the packaged build | **Add a switch that skips reading images on text pages.** A run option, on by default, lets a quick first pass skip A-24's image-region OCR, and every page it skips is disclosed as unread. Ruled by Alex over three alternatives: measuring a real full-corpus run first (recommended; several hours of idle machine time before anything changes), accepting the cost as built, and working on speed before the Word package continues. Accepted with the ruling: the switch changes what a run's identity records, so it needs a contract amendment. | 2026-09-11 |

**What the ruling was made on.** Timed with nothing else running on every 25th corpus PDF
(12 documents, 645 pages, 144 MIXED), extraction took 3.44 times as long with image
reading on, and nearly all of the added time is the OCR engine reading dense image
content ("Measured after the commit" under D-49). A real run extracts on 16 threads here
and the last full run took 103 minutes, so the whole-corpus cost is not measured.

**Clarified by Alex the same day: a run SKIPS those images unless the switch is turned on.** The
ruling above, and the question it answered, said "a run option, on by default, that lets a quick
first pass skip", which reads either way. The design pass read it as skipping by default and the
question had meant reading by default. Asked directly, Alex chose skipping as the default over
reading as the default (the recommended option). Accepted with it: a default run marks every PDF
page that carries a large image as not read, and the selftest, the determinism probe and the
acceptance tools must each turn reading on to keep exercising A-24.

**Status: ruled, not yet built.** Found before building, and binding on the build:

* The switch changes what section recognition reads, exactly as whether OCR ran does. It
  must reach `recognition_fingerprint` beside `ocr_ran`, or an approval reviewed with
  images read would apply, silently, to a run that skipped them (A-23's lesson).
* It must be recorded in the run identity, so two runs that read different text cannot
  share one.
* A page it skips carries `M_IMAGE_UNREAD`, the marker every other unread image carries,
  and must not count as a failed OCR attempt: `ocr_yield` counts every such page note as
  one, so a default run would otherwise warn that the OCR engine is dead.
* The screen's time estimate beside the primary action is `adapter.seconds_per_gb`, and
  its OCR-on rate is 6,182.4 s for the corpus, measured through `RealPipeline` before
  A-24 existed. For a run that reads images that figure now understates the wait. It
  still describes a run that skips them, which is the work it timed; for a run that reads
  them, the adapter's documented "no estimate" applies until such a run is measured.

## D-50 — documents embedded in a Word file are recovered as child documents (2026-09-11)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-50 | What happens to documents embedded inside a Word file | **Recover them as child documents**, the way email attachments and archive members already are: each extracted as its own document and linked to the Word file it came from, through the walker's existing `ZipExpansion` route. Ruled by Alex over disclosing them only for now, and over recovering only the Office files (stored as ordinary parts) while disclosing the OLE-wrapped PDFs and packages. Accepted with the ruling: document counts, the index and run identity change for every Word file that embeds a document. | 2026-09-11 |

**What the ruling was made on** (acceptance corpus, counts only; each counter was
validated on a file with known answers before the corpus was opened). 289 embedded
objects inside 49 of the 53 `.docx` files, every one stored inside the file rather than
linked: 138 Excel workbooks, 86 PDFs under four Acrobat ProgIDs, 48 Word documents, 13
`Package` objects and 4 PowerPoint files. 190 are stored as ordinary Office parts
(`.xlsx`, `.xlsm`, `.docx`, `.ppt`, `.pptx`); the other 99, the PDFs and packages, are
OLE compound files that must be unwrapped. Today not one of the 289 is read, and nothing
in a run says they exist. The extraction sweep had rated this medium and unverified.

**Status: ruled, not yet built.** It is built in the Word fidelity package.

## D-49 — a MIXED page's Bates locator comes from its text layer only (2026-09-10)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-49 | Where a MIXED page's Bates locator may come from | **The text layer only.** Image text on a MIXED page never contributes to that page's Bates zone: not to the stamp applied, not to format detection, not to the matter-prefix census, not to near-miss repair. A stamp burned into the image of a page that also has a text layer is missed, which is how every such page behaved before A-24, and a miss is the direction this product already prefers over a wrong locator. Ruled by Alex over two alternatives: take the text-layer stamp first and fall back to one read from image text, flagged for review (recovers burned-in stamps, but an embedded exhibit can still supply the number, disclosed rather than prevented); and treat image text like any OCR'd text (no further work, and a stampless page that embeds a stamped exhibit takes that exhibit's number as its own locator, with no warning). | 2026-09-10 |

**Status: built and committed on `build/sprint-5`** — see "Built, and what each
gate showed" at the end of this section. The line that stood here read "ruled, not
yet built", which was true when it was written.

### Why it had to be asked: what A-24's first draft did to the Bates zone

The zone is a page's first 3 lines and its last 8 (`BatesZone.head_lines`;
`tail_lines` = `_TAIL_LINES_BASE` 4 + `FOOTER_BLOCK_MAX_LINES` 4). The OCR text
inside one image region is joined with spaces, so each region adds exactly one
line. A-24's first draft APPENDED those lines after the text layer. Measured
against `_zone_stamp`, the function `apply_bates` uses:

| case | measured |
|---|---|
| eviction | a text-layer footer stamp leaves the zone at exactly 8 image lines, at 7 if a page-number line follows it; never when the stamp is in the first 3 lines |
| eviction, plus a different stamp on the last image line | **the foreign stamp is returned as the page's locator**, from 8 image lines up (every k from 8 to 24) |
| refusal | one image line carrying a different stamp beside the page's own gives `None`; a prefix-less 6-digit format meeting a chart axis (`120000 140000`) gives `None`; ordinary chart text with commas has no effect |
| the text layer carries NO stamp, an image does | before A-24 `None`; after A-24 **the image's stamp**, whichever placement is used |

The second row is the failure criterion 4 forbids outright — a locator that
points at a different document — and it was a defect in A-24's first draft, not
a latent one.

**Placement fixes eviction; it cannot fix the last row.** Placing image text
after the text layer's opening lines keeps every text-layer zone line in the
zone however many image lines there are. Over 15,000 randomized layouts after
normalization — header counts, blank runs, leading whitespace, the stamp at the
head, middle, end or above a page-number line — appending lost a text-layer zone
line in **13,081**; the new placement in **0**. But when the text layer carries
no stamp, placement is irrelevant: the image's stamp is the only one in the zone
either way, and whether it is the page's own production stamp burned into a scan
or a copy of another exhibit embedded in the page, no text can tell. Hence the
question.

**Exposure on the acceptance corpora is zero either way, and that did not decide
it.** Petrobras carries no Bates stamps at all (D-13), and MNFV is fully scanned,
so its pages are OCR'd whole and never become MIXED. "The corpus doesn't exercise
it" selects nothing; the failure that would arrive first on a stamped,
electronically produced matter is the silent wrong locator.

### What the ruling requires

* **The page record marks which of its lines came from images** — a field folded
  into A-24, so contract 2.3.0 is not bumped a second time.
* **Every read of a page's Bates zone reads the text layer.** `identify/bates.py`
  reads `page.text` in exactly three places — `detect_candidates` (which
  `propose_format` and `matter_prefixes` both call), and `_zone_stamp` and
  `_zone_near_miss` inside `apply_bates_reported`. Every other zone function in
  `src/` is handed text from OCR image tiles, or from pages that are never MIXED.

  **Corrected the same day: that enumeration searched `src/` only, and was
  incomplete.** A wider sweep found a fourth reader outside it:
  `tools/bates_acceptance.py:zone_only`, the criterion-4 acceptance harness, which
  cuts every page down to its zone with `evolve(text=...)` and copies every other
  field unchanged. It is the only code in the repository that rewrites a page's
  text after the page is built. On a MIXED page it would have left
  `image_line_span` pointing into text the reduced page no longer holds, and a
  bounds check cannot see that, because a stale span can still fit inside the
  shorter text. Folded into the D-49 build: the harness cuts the locator text and
  re-points the span at the image lines it carries.
* **The field survives resume.** `walker._page_from_jsonable` rebuilds a page one
  named field at a time; a field not read there is dropped on every resumed run,
  which would silently put image lines back into the zone.
* **Near-miss repair stays OCR-only on purpose**, and would have under any
  ruling: a MIXED page's own stamp lives in its text layer, which has no
  recognition errors to repair, so repair there could only ever act on image
  text.

### Found on the way

**The screen and the log disagreed about MIXED pages.** `needs_ocr_review` keys
on `ocr_conf`, not on kind, so it already handled MIXED, and the log calls it
directly. The screen's call site first filtered on `kind is PageKind.OCR` — a
second, private definition of "reviewable". Sprint 4's test for the original
99-versus-80 disagreement said the disagreement was now "unrepresentable", but it
exercised only the shared predicate, never the two call sites, so nothing could
see the filter. A new test runs one page of every `PageKind` through both real
call sites. **Watched RED by full node id before the fix:** "the screen flags 1
page(s) for review and the log records 2 … kinds carrying a confidence: ['ocr',
'mixed']".

The fix: one derived property, `PageRecord.read_by_ocr`, which every consumer
that asked "was this page OCR'd" separately now asks — the screen's review list,
the log's OCR counts, `ocr_page_count` for §10, `ocr_yield`'s dead-engine alarm,
the walker's progress counts and the selftest's OCR invariant. The screen's filter
is deleted rather than extended, because the predicate already rejects every page
without a confidence. `ocr_page_count` becomes an upper bound on OCR cost rather
than an exact measure, and its docstring says so: a MIXED page had only its image
regions read.

**Found, recorded, not fixed here:** the `[PHOTO]` block is prepended to page 1 of
a photo PDF, which can push a text-layer header stamp out of the head zone. It
predates A-24 and is the same class of defect. It is not folded into this package;
it needs its own measurement.

### Built, and what each gate showed (2026-09-10)

**Status, superseding the line at the top of this section: built and committed on
`build/sprint-5`.** Each part landed as its own validated patch,
and each gate below had to land on its stated side before the next part ran; a
test that passed when it should have failed stopped the sequence.

| part | gate | observed |
|---|---|---|
| A — the field, `locator_text`, extraction, the tests | 5 new tests must pass | 5 passed |
| | 4 must fail, for the stated reason | 4 failed: the parse-tree guard named `bates.py` lines 419, 1151 and 1153; the resume round trip returned `image_line_span` as `None` for `(1, 1)` |
| | contracts, pagemodel and extract test files stay green | 175 passed |
| B — the three Bates reads, the walker rebuild | those 4 must pass | 4 passed |
| C1 — the acceptance-harness test, before its fix | must fail | failed: the zone cut produced no candidate where the full page produced `MNFV 000391` |
| C2 — `zone_only` cuts the locator text | must pass | passed |
| fingerprint 1 — Codex-r2 tests pin dropped pages; a v1-refusal test | r2 tests pass; the refusal test must fail | passed; failed with one fingerprint on both sides (`dad507bf…`) under v1 |
| fingerprint 2 — format version v1 → v2 | the refusal test must pass | passed |
| regression | every touched test file | 277 passed across `test_bates`, `test_walker`, `test_codex_r2_findings`, `test_amendments`, `test_contracts` |

**One gap in that evidence, recorded rather than smoothed over.** Under part A the
two behavioural Bates tests were reported failing, but their failure messages were
cut off by an output limit. Their passing after part B — which changed nothing but
the three Bates reads and the walker line — is what shows they failed for the
Bates reason. That was inferred, not observed.

Over the finished tree, before a final scrub of quoted corpus text, the full suite
gave 1,544 passed and 1 skipped (`test_seam_population.py:144`, the RunRequest
GUI-to-pipeline seam). The scrub then replaced quoted corpus text in `contracts.py`,
this register and two tests' synthetic strings. The four test modules it touched
were re-run after it (279 passed), and `test_contracts.py` once more after one
string the scrub had missed was replaced (89 passed). The selftest over the final
tree: passed, 76 checks (75 at the start of Sprint 5), 26 pages across 18 documents, outputs byte-identical over 8 runs.

### Also found and fixed in the build

**The recognition fingerprint could not see A-24.** `recognition_fingerprint`
hashes project tokens, template id and version, and whether OCR ran. A-24 changed
the text section recognition reads — a MIXED page's image text is now part of it,
and the S-curve exhibit went from 131 characters to 2,094, past Tier 3's
300-character limit for a photograph page — without changing any of those inputs.
An approval given against the old recognition would have matched and been applied,
silently, to a different set of pages. Leaving the photograph class is the safe
direction; but a photographed contents page or schedule inside a MIXED page can now
land in a family it never did. The function's own docstring says a new recognition
input "joins the arguments here and is enforced the same day". This one is a
property of the code rather than of a run, so the format version moved v1 → v2 and
an approval carrying a v1 fingerprint is refused. No persisted approval exists to
invalidate — no person has yet driven the product (D-46) — so the cost today is nil.
The refusal test rebuilds the v1 value from the v1 recipe rather than asking the
function under test for it.

**Three Codex-r2 tests asserted a count that the new fixture changed.** An approved
`progress-photographs` omission dropped 4 fixture pages, not 3. Measured by running
those tests' own configuration, the fourth is fixture 15's page: 96 characters of
text layer beside an image a third of the page tall, OCR off, which Tier 3 calls a
photograph page. Not an A-24 regression — that page is a photograph page under
either routing; the corpus grew. The tests now assert WHICH four pages drop,
because a count also survives one drop being swapped for another.

**A-24 had a registry entry and no prose.** `test_amendments` caught it: the file a
reviewer is sent to must never lag the registry, which is how A-14, A-16 and A-17
each shipped. Written, and marked RAISED, NOT APPLIED until the flip.

**Recorded, not fixed:** fixture 15's image reads "NOTICE OF DELAY No 14 / APPROVED
12 MARCH 2019", and its page is still classified as a photograph page — 96
characters with OCR off, 134 with its image read — because Tier 3's photograph
class is a length test: under 300 characters beside a quarter-page image. That is
Tier 3's rule, unchanged by A-24, and it means an approved photograph omission can
drop a page whose image carries a notice. It belongs to the taxonomy work, not this
package.

**Recorded, not fixed — what A-24's disclosure actually reaches.** `M_IMAGE_UNREAD`
reaches a published `processing_log.json` only as a document note. The evidence-lost
count it feeds (`documents_evidence_lost`) is written into a log only when a run is
refused: on a published run `pipeline.run` builds the log before the accounting gate
computes that count, so `run.accounting_gate` is absent. Page notes reach no
deliverable, and the screen, the summary PDF and the index show none of it. That is
the sweep's confirmed disclosure-channel finding, `evidence-tally-never-emitted`; it
predates A-24 and is not fixed here. Checked against the code rather than assumed:
the publication path calls `build_log` before `accounting.check`, and only `_abort`
passes a report.

**Recorded, not fixed — two unmarked notes beside A-24's.** In `_extract_pdf` the
notes for a scanned page with OCR disabled or unavailable are plain strings with no
marker, so accounting cannot count them, while the image-region notes A-24 adds do.
With OCR off, a MIXED page's unread image is counted as lost evidence and a fully
scanned page's unread text is not. A-24's rule — every path that yields less
evidence carries a marker — is therefore true of every path A-24 adds and not yet of
these two. Nothing gates publication on the count and the count reaches no published
log, so they go with the Word package rather than force another full suite before
this commit.

**Recorded, not unified — the run summary's review rule.** `emit/summary.py` builds
its OCR review list with its own inline rule, the rounded confidence against the
threshold, instead of `needs_ocr_review`. It skips the exclusion that keeps near-blank
pages off the list, so it can list pages the screen and the log leave off. Left that
way on purpose: the confirmed finding `dense-page-collapse-filed-as-nothing-to-review`
says that same exclusion also hides a dense scanned page whose recognition collapsed,
because the engine drops low-scoring regions before lines are counted and
`OCR_REVIEW_MIN_LINES` cannot fire. The summary's flagged-page total still counts such
a page, though its printed list stops at eight. Unifying first would erase that last
counter-signal, so the two are decided together.

**Measured after the commit — what reading image regions costs.** Timed with nothing else
running, on every 25th corpus PDF in path order (12 documents, 645 pages, 144 of them
MIXED), each document once per configuration with the order alternated document by
document: extraction took 420.7 s with image-aware routing off and 1,449.1 s with it on,
3.44 times as long. The added 1,028.5 s is 7.14 s per MIXED page. A profile of one sample
document (`CER-1-212.pdf`, 4 MIXED pages) puts nearly all of it inside the OCR engine
reading 19 image regions, about 1,000 text boxes. The D-25 footer re-read never runs on a
MIXED page: it selects only pages OCR'd whole. The cost is the content being read, not a
wasted pass.

That is serial extraction time, not a run's wall clock. The walker extracts on
`min(16, cores - 2)` threads, 16 on the 24-core machine measured, and the last from-scratch
OCR-on run of the whole corpus took 103.0 minutes under contention (§10, measured
2026-08-02). Scaling the sample's added seconds per page to 17,732 pages gives about 7.9
hours of serial extraction: a projection, which a one-in-25 sample does not establish and
which parallel extraction reduces by an amount not measured. Two consequences follow, and
neither is measured yet: a full run now takes longer than 103 minutes by an unknown factor,
and more documents may cross the 3,600 s per-file limit. That limit is already
load-dependent, and a document crossing it is re-read serially, not lost.

## D-48 — the page that is BOTH, and the rule that only covered exceptions (2026-09-10)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-48 | How the record says a page is both native text and an unread image | **Add `PageKind.MIXED`, contract 2.3.0 (amendment A-24).** Ruled by Alex over three alternatives: a per-page `text_sources` field (larger contract change, two fields describing overlapping things until `PageKind` retires), keeping `kind=NATIVE` and appending OCR inline (the page then reports NATIVE when part of its text was OCR'd, and `ocr_conf` has nowhere honest to live), and routing the whole page to OCR as `kind=OCR` (a page 90% native text labelled OCR, inflating the reported OCR exposure). The alternatives all make the page record assert something false about where its text came from, and provenance being checkable is the product. | 2026-09-10 |

### What was measured, before anything was changed

The 2026-09-09 audit reported that a PDF page with a native header over 40
characters plus a text-bearing image does not get routed to OCR, from a
synthetic reproduction. It was reproduced independently and then taken to the
real corpus, because a synthetic case establishes that a defect exists and says
nothing at all about whether it matters.

**Provenance of the corpus figures, stated plainly.** The full-corpus scan below
was run by a delegated agent, not by hand. Two independent checks corroborate
it: its page total (17,732) matches the committed
`sections_2026-08-17.json` artifact exactly, which is what establishes it read
the same corpus whole; and the exhibit page was re-extracted directly, before
and after the fix, with the output pasted below. The per-page 3,573 tally
itself has **not** been re-derived independently — it is a delegated
measurement with a corroborated denominator, which is stronger than a
projection and weaker than a hand-checked count. Treat it as the former.

**On the acceptance corpus** (`Desktop\Petrobras\Petrobras\Project FIles`, 298
documents, 17,732 pages — the page count matches
`docs/verification/artifacts/sections_2026-08-17.json` exactly, so it is the
same corpus, whole, with zero read errors):

| measured | |
|---|---|
| pages whose image covers ≥25% of the page | 3,683 |
| of those, routed to OCR | 110 |
| **never sent to OCR, nothing said** | **3,573 — 20.15% of the production** |
| documents containing at least one such page | **290 of 298 (97.3%)** |

**The exhibit.** `CER-1-462.pdf` page 11, a weekly progress report. Image share
60%. What the shipped extractor delivered: the report's letterhead block and its
page-number line, 131 characters. (The text itself is not quoted: the corpus is
client data, and D-12 permits summary figures only.)

What is actually on the page: three progress S-curve charts, each with plan,
forecast and actual series. On a delay claim those curves **are** the evidence.

Status `FULL`. Document notes `NONE`. And the Stage-6 page-accounting gate —
the gate whose job is Principle 1 — reconciled to **zero discrepancy**, because
the page *was* counted. **Counted is not read**, and the two had never been
distinguished.

### The boundary, measured rather than restated

Sweeping header length one character at a time: routed at 39 stripped
characters, not routed at 40. The condition is `len(page.extract_text().strip())
>= _NATIVE_TEXT_FLOOR`, per page. The reviewers' "more than 40 characters" is
off by one, in the reassuring direction.

Two further facts neither review stated:

* It is not a "header". It is the page's whole text layer, whatever produced it
  — letterhead, footer, Bates stamp, page number, or their sum.
* **Whitespace counts.** `.strip()` removes only the ends. Two glyphs spaced
  across a page measure 40 characters and suppress OCR for that page forever.
  Measured: five fully scanned pages carrying `CONFIDENTIAL - SUBJECT TO
  PROTECTIVE ORDER` (42 chars) plus a Bates number route to OCR **not at all**;
  shorten the legend to `CONFIDENTIAL` (24 chars) and all five route and the
  body is recovered. **Applying a protective-order stamp to a production
  silently blinds the extractor to it.**

### Two subsystems, one page, opposite answers

**Before this amendment**, `_page_image_share()` had exactly one caller:
`pdf_spans`, which `extract()` invokes *after* `_dispatch` has already finished
extracting. So the function that measures "is there a substantive image here"
ran on the same bytes, in the same call tree, and its answer arrived after the
routing decision was irrevocable. (Line numbers are deliberately not quoted:
this amendment moves them, and a register entry that pins a line is wrong by
its next commit. The claim is about call ORDER, which is the part that mattered.)

A-24 adds the second caller — the routing decision itself — which is the whole
fix.

On the exhibit page it returns 60%, correctly, and Tier 3 uses it to label that
page **"Photograph / figure page — 60% of the page covered by an image"**. The
recognizer knew exactly what the page was. The extractor, looking at the same
page, saw `130 >= 40` and declined to read it.

The fix therefore reuses `PHOTO_MIN_IMAGE_AREA_SHARE` (0.25) rather than
introducing a second bound. A separate constant would only let the two drift
apart again.

### Why the suite never caught it, and why that generalizes

`test_mixed_pdf_routes_page_by_page` has existed since Sprint 1, is green, and
always will be. Its fixture, `03_mixed_transmittal.pdf`, measured:

| page | native chars | images |
|---|---|---|
| 1 | 63 | **0** |
| 2 | 0 | 1 |
| 3 | 46 | **0** |

Mixed **pages within a file** — never mixed **content within a page**. The
fixture builder's own docstring calls it "the audit's untested case".

The same assumption is written into `PageKind`'s docstring ("§3 requires mixed
native/scanned PDFs to be handled page-by-page"), the fixture, the test name and
the routing line. **Four places agree with each other and all four encode the
same wrong model.** No review round caught it because it is not a slip; it is a
definition.

**The class, stated at the confidence it was actually established.** A survey of
the seven extraction-side test files reported that roughly seven in ten tests
assert only the SHAPE of extractor output — page counts, enum kinds, note
presence, a structural prefix — and never that source content survived. **That
ratio is NOT quoted here as measured.** Its denominator (258) reproduces
neither the 230 test functions in those files nor the 403 cases pytest collects
from them, so the figure has no denominator anyone can check and is recorded
only as the lead that prompted the check.

What IS verified, by reading the three tests directly:

| test | what it asserts | what it never asserts |
|---|---|---|
| `test_mixed_pdf_routes_page_by_page` | the three pages' `PageKind` values and `ocr_conf` None-ness | that any page's text is correct |
| `test_docx_is_one_synthetic_page_with_the_approximation_disclosed` | one page, kind SYNTHETIC, a note containing "no page boundaries" | any content, or its order |
| `test_xlsx_is_one_page_per_worksheet` | two pages, and that page 0 starts `[sheet: Register]` | that any cell VALUE reached the output |

Each is green, each is well named, and none can fail when the content is gone.
That is the class, and it is how 1,529 green tests coexisted with silent
content loss. **Re-deriving the proportion honestly is outstanding work**, not a
number this entry is entitled to.

Recorded because it cost something: the ratio came from a cheap-tier survey and
went into a draft of this entry before its denominator was checked. The rule it
broke is this register's own — state the denominator with every figure — and
the check that caught it was counting the tests independently rather than
relaying the number.

### The rule that only covered exceptions

Codex review #1's B-3 required that **every exception path yielding less
evidence carries a marker**, and built the vocabulary for it —
`TRANSIENT_MARKERS`, `FINAL_MARKERS`, `has_evidence_marker()`, counted by
`verify/accounting`.

Every defect this sweep found is a path that yields less evidence **without
raising**: a routing decision, a format part the extractor never opens, a cell
whose value was not stored. Nothing throws, so nothing was marked, so the
document reported `FULL`.

A-24 widens B-3 from *every exception path* to **every path that yields less
evidence than the document holds**, and adds `M_IMAGE_UNREAD` as the first
member of that set. The machinery is reused, not reinvented.

### What shipped

* `PageKind.MIXED`; `PageRecord.validate()` and `make_page()` require a
  confidence on it, for the same reason an OCR page needs one — otherwise the
  OCR'd half of the page is exempt from §4 Stage 2's threshold, which is the
  same silence one layer down.
* Image-aware routing at `_extract_pdf`, on Tier 3's own threshold.
* `_ocr_pdf_regions()` reads **only the image regions**, never the whole page.
  A MIXED page already has a text layer better than any OCR of the same glyphs,
  so a whole-page pass would produce two readings of one line and force a
  similarity judgement to reconcile them — the OCR of a letterhead is *nearly*
  the native text and never equal to it. Reading only what the text layer does
  not cover makes duplication **impossible by construction** rather than
  filtered by a tuned threshold.

  **Withdrawn 2026-09-14 (D-58): this claim was false.** Image regions are
  image rectangles, not the parts of the page the text layer leaves uncovered,
  so typed text lying on a picture (a letter on full-page stationery, a
  searchable scan, a stamp on a scan) is read twice: once from the text layer
  and once by OCR. A mask that removed it lost scan content, and Alex ruled that
  duplication, which loses nothing, is the accepted limitation. Corpus exposure
  is under D-54 and D-58.
* The page is rendered **once and sliced**, for the reason `_band_tiles`
  records: a per-region `get_pixmap` clip re-decodes the page's embedded image
  every time, and on this corpus a page can be a 230 MB photograph. An earlier
  build did that and its acceptance run was killed at over an hour and a half.
* Disclosure on every branch: OCR disabled, OCR unavailable, geometry
  unmeasurable, regions unreadable, and regions read that contained no text —
  the last counted rather than marked, because "we read the image and it has no
  words" is a complete answer about a site photograph, and a warning that fires
  on the normal case teaches an operator to stop reading warnings.

**Verified on the exhibit page after the fix:** kind `MIXED`, `ocr_conf`
0.7781, 131 characters → **2,094**, all three S-curve titles and their plan /
forecast / actual series present, the letterhead present exactly once, and the
document now reports `PARTIAL_OCR_FLAGGED` rather than `FULL` because 0.778 is
below the 0.85 review threshold. It goes to a person, which is the point.

**Consequence to carry:** documents will move from `FULL` to
`PARTIAL_OCR_FLAGGED` in numbers. The OCR review-flag count Sprint 4 tuned from
99 to 11 is measured against the old routing and **will change**. It has not
been re-measured yet; do not quote 11 as current.

## Sprint-5 kickoff — D-46, and the selftest finally proves the feature (2026-08-19)

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-46 | Sprint 5's objective | **FINISH D-41.** Sprint 4 closed one of D-41's three stated gaps (the `.exe` is built and verified) and left two: no human has driven the product, and `selftest` did not cover the reduction feature. Chosen over the citation checker (new scope on a product nobody has driven), criterion 4 (well-defined but does not need the product driven), and tiers 2/4 (grows a feature nobody has used — Sprint 3's mistake, which D-41 was written to correct). | 2026-08-19 |
| D-47 | Sprint 4's merge | **MERGED to main at `6e119a5`** on Alex's explicit authorization, with the Codex round-4 review **skipped**. Recorded plainly: rounds 1–3 were reviewed and closed; the round-4 delta — the two A-R3 fixes, the gate-question ruling and the `symtable` guard — is the one part of this sprint nothing external checked. | 2026-08-19 |

### The selftest now drops a page, and says who approved it

D-41 measured `omission`/`approv` at zero occurrences in `selftest.py`. By the
end of Sprint 4 they read 4 and 5 — and the selftest still **dropped zero
pages**, because every one of those references was an identity probe. The
diagnostic a colleague runs on their install could not tell them whether the
feature that removes pages from their evidence worked.

Five checks now exercise it end to end, on a **second run** rather than a
modified first: the first run's corpus hash is what the determinism proof rests
on, and reducing it would move that hash and re-baseline the very claim the
proof exists to make.

| check | measured |
|---|---|
| an approved omission actually DROPS pages | 3 pages, `progress-photographs` |
| every dropped page names the person who approved it | 3 entries, 3 with approver and time |
| the run identity records the approval that caused the drop | 1 omission snapshot |
| page accounting reconciles WITH pages dropped | 25 in = 22 kept + 3 dropped |
| withdrawing the approval keeps every page | 0 still dropped |

**Watched red, accidentally but validly.** A mutation script that removed
`approved_by_family[approval.family_id] = approval` was killed by a timeout
before its `finally` could restore the file, leaving the product broken for
several minutes. The selftest reported exactly the two failures it should —
*"0 page(s) dropped"* and *"0 drop entry/entries"* — which is the fail-before
these checks needed.

**And it cost me a wrong diagnosis on the way**, recorded because the lesson is
about method rather than code: I read the 0-drop result as a possible
nondeterminism in the product and spent four probes on it before checking
`git status`. **A killed patch script leaves the tree in its mutated state; the
first question after a surprising result is what the working tree actually
contains.**

### Two defects found in passing

* **`--runs 1` failed the gate meaninglessly.** Determinism is a comparison
  between runs, and one run has nothing to compare against — but the flag
  accepted it and printed a bare `DETERMINISM FAILED`, which reads as "this
  product is non-deterministic". Now refused with that sentence as the reason.
* **The drop log's shape is not what the first draft of the check assumed.**
  Attribution lives in `content.drops`, not `documents[].sections_dropped`. The
  check failed against a correct product until it was corrected — worth the
  comment it now carries, because a diagnostic that calls a right answer wrong
  teaches an operator to distrust the diagnostic instead of the evidence.

### Not measured: the gate's wall clock

The two added runs cost **0.6 s** measured directly (0.3 s each, OCR disabled,
against an 11.2 s OCR run). A full selftest timed at 161 s earlier in the day
and 322 s afterwards, but **that comparison is contaminated** — two pytest
processes under the system interpreter were consuming ~880 CPU-seconds during
the second measurement, and a third external workload started after. No
wall-clock claim is made here; the 0.6 s delta is the part that was measured
cleanly.

## Codex Sprint-4 round 3 — NOT PASSED, and both blockers came from the round-2 fixes (2026-08-19)

### A-R3-1: the A-23 wiring crashed the public API's simplest call

`run(config)` with no options at all — the signature's own documented default —
raised `AttributeError` at Stage 4. `PipelineOptions.walk` is optional and
`run()` constructs `PipelineOptions()` itself, so `opts.walk` is `None`.

**The function already had the answer.** Two hundred lines above the crash it
derives `ocr_ran = (opts.walk or walker.WalkOptions()).ocr_enabled`, for exactly
this reason. My fingerprint call read `opts.walk.ocr_enabled` instead of using
it. The fix is one identifier.

**Why 1,521 tests over eight runs did not see it:** every completed-run case in
the suite supplies explicit walk options. Nothing exercised the default. A suite
can be large, green, repeated, and still silent about the shortest path through
the code — which is the same lesson as B-R2-1 wearing different clothes, and the
second time this sprint that a green suite was not evidence about the thing I
had just changed.

### A-R3-2: withdrawing the last approval left its message standing

`_warn_if_stale` returned early on an empty scope collection **without clearing
what it had already written**, so the setup screen went on saying "1 approval(s)
carried … still apply" after the last approval was withdrawn.

The root cause is worth naming because the naive fix is also wrong: one label,
`_tokens_hint`, carried two different facts — the D-39 token-proposal guidance
and the retained-approval status — and each author wrote it directly, so
whichever spoke last erased the other. Blanking it on withdrawal would have
taken the proposal guidance with it. The two strings are now held separately and
the label is rendered from both, which makes the empty case a re-render rather
than a special case, so there is no early return to forget.

**An early return is a promise to have written nothing.** This method had
already written something.

### The gate question, ruled

Codex asked whether an empty RUN fingerprint should fail closed when the
approval carries one. **Alex ruled yes (2026-08-19).** The fallback exists for
one case — an approval given before contract 2.2.0, compared on its named fields
— and the symmetric condition covered a second case nobody intended. The
asymmetry is now deliberate and commented as such: an approval that asserts a
recognition configuration is refused by a run that cannot produce one, because
the safe reading of "cannot show it matches" is "does not".

No shipped path reaches it, which is exactly why it costs nothing to close.
Leaving it open would have been the same "no path reaches it" argument that left
the OCR sibling latent rather than absent.

### D-R3-1: my own guard reported what it could see, not what was true

The undefined-name guard added last round built **one module-wide `defined`
set**, so a local, a parameter or an `except … as` name anywhere in a file made
every load of that spelling look defined. Codex supplied a two-function
counterexample. Rewritten on :mod:`symtable`, which distinguishes a global
reference from a local binding of the same name — the distinction the guard
needed and did not have.

**And the guard now guards itself**, against all three shapes the review named.
A guard whose own failure mode is untested reports what it can see; that is why
this was found by a reviewer rather than by its own suite.

## Codex Sprint-4 round 2 — NOT PASSED, and the sibling hunt found a second one (2026-08-19)

### B-R2-1: the field existed, the amendment claimed it, nothing populated it

Contract 2.1.0 added `OmissionSnapshot.project_tokens`. A-22 said it was "hashed
like every other field of the snapshot." **The one site that turns approvals
into the persisted, hashed snapshot never copied it**, so it silently took its
default. Measured: a run dropping three pages and a run dropping none shared a
run identity — the exact collision the amendment says it closes.

`apply_sections` was tested and correct. The defect lived in the gap between the
decision and the record of it, which is the gap a direct unit test cannot see.
The regression is therefore a **real pipeline run**, as the review required.

**The guard matters more than the fix.** A test now reads the dataclass and the
construction site and fails if any field present on both `OmissionSnapshot` and
`ApprovedOmission` is not fed from the approval. A hand-written list would have
to be maintained by the same change that adds a field — which is the change that
forgets.

### A-R2-1: the warning I added for B-1 was itself wrong, twice

Both halves were operator-facing and both fired in ordinary use.

* It compared the **raw** field against a **canonical** scope, so typing
  `MV32, BOMESC` against an approval reviewed under `("BOMESC","MV32")`
  announced that the pages would be kept pending re-review — moments before the
  run dropped them under that very approval.
* It described a **mixed-scope** retained set by its **first** approval's scope.
  Approve under A, correct the names to B, approve another family under B: the
  message then claimed all of them still applied or none did, decided by
  insertion order.

Fixed by comparing with the same canonical rule Stage 4 uses, and by taking one
scope **per approval** rather than a count and an exemplar.

### A-23: stop finding the components one at a time

The hand-back asked Codex to hunt siblings among `limits`, the master index and
the Bates pattern. Codex found none, and its reasoning is right — but the hunt I
ran alongside it found one those three did not cover:

**Whether OCR ran.** A photographed schedule table classifies as
`Photograph / figure page` unread and as `Schedule / activity table` once OCR
recovers its grid, so an unchanged approval for progress photographs **drops it
in one run and keeps it in the other**. `ocr_enabled` is not a `RunConfig` field
at all — it is a `WalkOptions` parameter — so auditing the contract's fields
would never have found it. Not reachable from the shipped GUI, which always runs
OCR on: latent, not live.

**Alex ruled the fingerprint (2026-08-19)** over patching one more field:
`recognition_fingerprint` covers tokens, template id and version, and whether
OCR ran, and a new recognition input joins it and is enforced for every approval
the same day. The named fields stay, because they are what the warning says out
loud — A-R2-1's lesson one layer down. Amendment **A-23**, contract **2.2.0**.

### Three findings of my own, disclosed

* **Two probes in the sibling hunt proved nothing and I reported the first one's
  shape before checking.** The first ran with **OCR disabled**, so the three OCR
  rows could not change a character by construction; it also guessed five
  `limits` field names that do not exist, each silently skipped, and never
  tested the master index at all. The second fixed those and still measured
  nothing, because `RunConfig.limits` is **stamped by the run, not read by it** —
  only `emit/log.py` reads it, to write the identity. Varying those fields
  changes nothing because nothing consults them.
* **A patch script printed "import added" and added nothing — for the third time
  this sprint.** It matched a parenthesized import spelling the file does not
  use. Each time the full suite caught the `NameError` and the targeted runs did
  not, because the failing line sits in a method nothing had called yet. Now
  guarded: `test_no_module_references_a_name_it_never_defined_or_imported`
  walks every module's AST and fails on a name that is neither defined,
  imported, nor a builtin. Watched red against the real defect.
* **A heredoc turned `` into a literal backspace byte** inside a test's
  regex, so the guard silently matched nothing and reported every field as
  unpopulated. Found by reading the bytes, not the text.

## Codex Sprint-4 round 1 — NOT PASSED, and D-39's central argument was wrong (2026-08-19)

Five blockers. **B-1 refuted the load-bearing claim of the entry below**, in the
exact shape the review request asked to be attacked — and which I named in that
request and did not chase myself.

### B-1: a token edit widens an approval already given

D-39's argument for shipping a demonstrably weak derivation was: a wrong token
can only make a section MATCH a family, and under D-34 a match is an OFFER,
never a drop. **True only for a run with no existing approval.** The product
retains approvals for the next run of the same matter, so:

1. Run a matter, engage a lever on the waterfall.
2. Notice DocIQ missed `BOMESC` — the derivation provably cannot find it — and
   type it in. **This is the corrective step D-39 exists to provide.**
3. Run again. Stage 4 selects the retained approval by `family_id` alone.

Measured on the real resolver: **0 pages dropped before the edit, 1 after, with
no new approval given.** A drop nobody attributed, reached through the workflow
the feature was designed around.

**The fix is the rule the contract already stated.** An approval was refused
across template versions because "a template version can change what a family
matches, so an approval given against one is not an approval of the other."
Project tokens have that power through the same function. `ApprovedOmission`
and `OmissionSnapshot` gain `project_tokens` (amendment **A-22**, contract
**2.1.0**), enforced beside the matter and template checks, fail-closed with a
warning naming the ruling that did not apply. **Alex ruled (2026-08-19): warn at
setup AND fail closed at Stage 4** — so the operator learns when they edit, not
after a ten-minute run.

Two halves were asserted separately, because refusing *every* approval would
also have made the failing test pass and would have made the product useless: an
approval reviewed under the run's tokens **still drops**, and one reviewed under
a different spelling of the same set is **not** treated as different.

### The other four

* **A-1** — the template checklist's forward button raised `AttributeError` on
  every click: D-38 deleted `ProfileChecklistView.profile` and `_emit_accept`
  still emitted it. The existing test proved the button was **enabled** and
  never pressed it. An enabled button and a working button are two claims.
* **A-2** — choosing a second matter kept the first matter's project names. The
  "don't overwrite a human edit" guard was correct and **unscoped**, so it
  treated matter A's *proposal* as a human edit belonging to matter B, and
  hashed A's names as B's configuration. Scoped to the source root.
* **B-2** — `run()` built the config from the request's tokens and the waterfall
  from the adapter's constructor default, so a drop the run made was redrawn as
  an unknown, non-engageable row. The regression is behavioral over a real run,
  as the review asked; a source-text assertion would pass for any rewrite that
  reintroduced the defect by another spelling.
* **B-3** — every `output_manifest.json` claimed the run identity covered
  profile snapshots and `profile_hash`, which contract 2.0.0 removed. **A test
  asserted those words were PRESENT**, pinning the false claim green. The
  replacement derives from the live contract instead of a typed list.

### What this round says about the process

**Three of the five were introduced by this sprint's own work, and two of those
were the same class as defects it had already fixed once.** The register's D-39
entry records three instances of "a rule asserted in prose that the code did not
enforce"; B-1 is a fourth, and B-3 is a fifth — a claim that outlived the code
it described, which is precisely [[withdraw-the-claim-not-just-the-code]].

**A-21 was still sitting at `status = "raised"` three commits after it landed**,
found only while writing A-22. The registry check cannot catch it: it verifies an
*applied* amendment names a real commit, and a *raised* one is legitimately
waiting. The two-step only works if the second step happens.

**And a "success" message measured nothing again.** The script adding
`canonical_tokens` to `adapter.py` matched a parenthesized import form the file
does not use, printed "import added", and wrote an unchanged file. The full
suite caught the `NameError`; the targeted runs never touched that path.

## D-39 EXECUTED — the corpus proposes its project names, the expert decides them (2026-08-19)

D-39's ruling bound two constraints: the derivation must be **deterministic**,
because the token list is a hashed run input (A-19); and the derived list must
be **shown**, so "DocIQ treated MV32 and PETROBRAS as project names" is a
visible statement rather than an inference. Both are met. The first is
mechanical. The second turned out to be the one carrying the weight.

**The derivation was measured before it was built, and it is not good.** Four
deterministic rules were run over the real corpus (89 outlined documents, 298
files):

| rule | what it returned |
|---|---|
| by label frequency | PROGRESS, ENGINEERING, TOPSIDE — section words. §2's failure, reproduced exactly. |
| not in the template | barely different: the template names 19 families, the corpus has 522, so most real section words are already "unknown". |
| **also in the FILENAMES** | MV32, MI20, T1R1 — and REV, 001, WEEKLY. |

The third rule is the one that ships, and **no threshold separates its hits
from its misses.** Raising the filename bar to catch `MI20` (24) and `T1R1`
(33) drops `MV32` (5), the most important token in the corpus; lowering it to
keep `MV32` admits `TOPSIDE`. Worse, `BOMESC` and `YARD` — the two
highest-frequency project-tokened labels at 48 occurrences each — **appear in
no filename at all**, so this rule cannot find them by construction.

Measured over three real folders, precision is not merely imperfect, it is
**unstable in the folder's size and mix**:

| folder | PDFs | proposed | genuine |
|---|---:|---|---:|
| Monthly Reports | 91 | MV32, MI20, T1R1, PB, MEETING | 4 of 5 |
| Weekly Progress Reports | 207 | TOPSIDE, MV32, PROJECT | 1 of 3 |
| both together | 298 | TOPSIDE, MV32, PROJECT, MI20, T1R1, PB, MEETING | 4 of 7 |
| a 2,528-file multi-matter tree | 2,528 | 21 names incl. SCHEDULE, CRITICAL, DELAY, PLAN, IMPACT, EXHIBIT | 4 of 21 |

`BOMESC` and `YARD` appear in none of them. The last row is not a matter — it
is a folder holding several — but an operator can point at one, and what it
shows is the rule degrading toward §2's original failure as the vocabulary
widens.

**So the ruling's second constraint is not a nicety, it is what makes the first
half shippable.** The list lands in an editable field on the setup screen with
a hint that says what it is; the operator strikes out the wrong ones and types
the missed ones; and what they leave is what the run records and hashes. A
proposal arriving after they have typed does not overwrite them — the late
proposal is discarded, not the correction. An empty proposal says so in words
rather than presenting a blank box that reads as a broken feature.

**The cost of a wrong token is bounded, and in the direction that matters.**
Stripping a token can only make a section MATCH a template family, and under
D-34 a match is an OFFER. A wrong token costs an offer; it cannot lose a page.
That is the whole reason a rule this unreliable is allowed near the pipeline,
and it should be read as the load-bearing sentence of this entry.

**It runs off the GUI thread, and that was measured rather than assumed.** The
proposal opens every PDF in the tree for its outline: 0.22s over 207 files,
0.65s over 298 — and **2.79s over 2,528**. Three seconds of frozen window at
the moment a folder is picked reads as a hang, not as a feature, so it moved to
the same QThread-and-worker shape the run uses. That surfaced a second defect
worth naming: an asynchronous proposal can arrive **after the operator has
picked a different folder**, filling the field with matter A's names while
matter B is selected — confident, wrong, and silent. The worker therefore emits
the source path alongside the tokens and a proposal whose folder is no longer
selected is discarded.

**One identity defect found and closed while wiring it.** `("BOMESC", "MV32")`,
`("MV32", "BOMESC")` and `("MV32", "bomesc")` produced three different run
identities for one run: matching folds case and removes every token regardless
of order, so all three reduce identically. An identity that moves when the
reduction does not is a false "different configuration" the next time two runs
are compared — the mirror of the defect A-19 exists to prevent. Canonicalized
(upper-cased, de-duplicated, sorted, blanks dropped) in `RunConfig.__post_init__`
rather than at either entry point, because the setup screen and the CLI both
supply tokens and a normalization applied at one would leave the other minting
spurious identities. Measured: five spellings, one identity; a genuinely
different set still moves it.

**No new amendment.** `project_tokens` entered the contract as an A-19 identity
input and its meaning is unchanged; the canonicalization narrows the spellings
that reach the hash, and no shipped run could have carried a non-canonical one
because until this commit nothing supplied the list.

**A defect in the first draft of the tests, recorded because the class is the
point.** Two guards read green under mutation. The noise filter had been written
twice — once per loop — so removing either copy left the other one filtering;
and the fixtures spelled their filenames `REPORT-REV3`, which tokenizes to
`REV3`, so the tests never contained the token they asserted about. Fixed as a
class: one `_is_noise` predicate both loops call, and fixtures carrying the bare
token. The determinism test was weak for a third reason — every document listed
its tokens in the same sequence, so reversing document order changed no
ordering at all; it now reverses within each document as well, over two tokens
deliberately tied on count, so only a total sort key can pass it.

Twelve guards mutated one at a time, each watched RED against its own test by
full node id, then green on revert.

**`--mock` is a shipped flag, so the mock implements it too** — and the first
attempt broke an architectural rule to do it. A person can drive the whole
product without touching a real matter, and a step that silently never
populates there reads as a broken feature; so the mock was given the proposal by
*calling the real derivation over its own corpus*. `test_import_graph` failed on
all eight verification runs: **the GUI may not import a pipeline package**, and
`dociq.sections` is one. The rule is right and the clever version was wrong. The
mock now holds a literal, computed from the rule rather than chosen, and a test
outside the GUI recomputes it and fails if the two drift — so the boundary holds
and the list cannot go stale.

It is *not* a demonstration of accuracy: the mock has no outlines, so each
document's stem stands in for its labels, which makes the filename test vacuous
and the proposal noisy (nine names, one of them a project). Recorded in the
method, because a reader watching the mock propose `CORRESPONDENCE` should know
why.

**The rule that caught it is worth naming.** `FORBIDDEN` in
`test_import_graph.py` enumerates the pipeline packages the GUI must not reach
into. It cost eight full-suite runs to find because it was introduced *after*
the targeted suites I had been re-running — the failure was outside the three
files I was watching. A targeted re-run is not a verification.

**A fourth, found by asking what the corpus does not exercise.** The proposal
keyed its documents by BASENAME, so two `Weekly Report.pdf` in different
subfolders counted as one document — undercounting the spread a token needs to
clear `min_documents`, and withholding a name with no symptom at all. Measured:
**zero colliding basenames** across both the 298-file corpus and the 2,528-file
tree, so nothing here would ever have shown it. That silence selects nothing:
the failure arrives on the first matter that collides, and it arrives quietly.
Keyed by path relative to the matter instead, and watched red against the old
keying.

**The canonicalization above was itself wrong, twice, and both were found by
testing the claim rather than the code.** "Matching folds case and ignores
order" is the sentence the whole design rests on, and neither half of it was
true as written:

* **It folded LESS than the matching does.** `strip_project_tokens` folds each
  token with `normalize_label` — accents removed, non-alphanumerics collapsed —
  so `PETROBRÁS`/`PETROBRAS` and `T1-R1`/`T1 R1` strip identically. Upper-casing
  alone left each pair as two run identities for one reduction: the exact defect
  canonicalization was added to close, half-closed. Fixed by defining the fold
  ONCE, as `contracts.fold_label`, with `normalize_label` delegating to it —
  two copies of a fold are a fold that can disagree with itself.
* **Sorting the list CHANGED the reduction.** Tokens were applied in the
  caller's order, and a token that is a word-subsequence of another gives a
  different answer depending which runs first: `("FPSO ALMIRANTE BARROSO",
  "BARROSO")` removes the whole vessel name, and the sorted order — `BARROSO`
  first — strands `FPSO ALMIRANTE` in the label. So the canonical form silently
  altered the reduction it claimed to be the canonical form OF. Fixed by
  applying tokens LONGEST FIRST, which makes order-independence a property of
  the code rather than an assertion about the operator.

Naming an FPSO and its short name in one list is an ordinary thing for an
expert to do, not a contrived input.

**Three instances of one class in one sprint** — the mock importing
`dociq.sections`, the contract importing it back, and a canonical form that did
not agree with the behavior it normalized. Each was fixed where it was found and
the class was not hunted until the third. That is the failure mode
"fix the class, not the repro" names, recorded here because the register is
where it will be read next time.

**A third defect, found by rendering the screen rather than by reading it.**
Inserting the field as step 3 left the output folder still labelled 4, so the
setup screen showed **1, 2, 3, 4, 4** — a wrong instruction about where the
operator is, not a cosmetic slip. Guarded as a property of the whole screen
(the numbers must be 1..n exactly once) rather than against an expected list,
because the defect is created by *inserting* a step and a pinned list would be
edited by the same change that breaks it. Watched red against the real bug.

**A measurement in the first draft of this entry was itself wrong**, and is
corrected above rather than quietly removed: it reported that an 11-document
folder proposed nothing, from a path that does not exist. The proposal was
empty because there were no files to read. The empty case is real and tested —
it is what a matter with no repeated identifier produces, and it is the safe
direction — but no real folder in this corpus was observed producing it.

## D-42 EXECUTED — retired names are tombstoned (2026-08-19)

`_STALE_PATTERNS` splits into `_EMITTED_PATTERNS` (what this build writes) and
`_RETIRED_PATTERNS` (what it used to write and still removes). `profile/*.yaml`
is the first tombstone.

**B-8's first real instance, and it arrived exactly where the scoping survey
predicted.** B-8 says a file at a name this build no longer emits stays in a
matter folder forever, unaccounted for — the manifest is built over STAGING and
has never seen the destination. It stayed theoretical for three sprints for one
reason: across every commit that ever touched the cleanup list, **no name had
ever been retired.** D-38 retired the first one.

Measured, not argued: a Sprint-2 matter folder holding
`profile/modec-mpr.v1.yaml`, run through this build, has the file removed. With
the tombstone deleted the file survives — watched red.

**What this closes and what it does not.** It closes every case DocIQ can create
itself, which is all of them for now. It does NOT close B-8's general case: D-32
deleted the durable inventory of what the last run actually published, so a file
some other tool left, or one written by a build older than this list, is still
unaccounted for. The register should not read as though B-8 is closed.

**The list only ever grows**, and a test pins it by name rather than by count —
a count passes when one entry is swapped for another, which is exactly the edit
that would strand a file.

## The OCR review flag, re-grounded (Alex, 2026-08-18)

Raised by Alex driving the packaged `.exe` on a real matter: *"we had 99
low-confidence OCRs… the files OCR'd are in good shape and it's not apparent
why."* Full measurement: `docs/verification/ocr_threshold_2026-08-18.md`.

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-44 | The review flag disagreed with itself, fired at an uncalibrated threshold, and fired on blank pages | **FIX ALL THREE (Alex).** (a) ONE predicate — `contracts.needs_ocr_review` — used by the log, the screen and the extractor, deciding on the ROUNDED percent, because that is the number displayed and recorded. The screen compared the raw float and the log the rounded percent, so 19 pages at confidences like 84.73% were shown to the operator and **left out of the audit record**. (b) The default threshold moves **85 → 80**, measured: over all 377 OCR pages the distribution is ONE population (median 86.3%, modal band 85-89 holding 236 pages) and 85 sat on that band's left edge, flagging 26.3%. D-19 had already measured the engine's own mean at 86.28% on this corpus. 80 is where the distribution breaks. (c) A page with almost no text AND almost no lines is excluded from review and **counted in the log** as `ocr_pages_without_usable_text` — 11 flagged pages carried under 20 characters, with confidences repeating exactly across documents, which is one speck of noise read as one token. Combined effect on the run that raised it: **screen 99 / log 80 → 11 / 11.** | 2026-08-18 |
| D-45 | Tesseract, which D-19 wrote off | **BENCHMARK IT (Alex) — D-19's cancellation is reversed in fact.** D-19 said the Tesseract evaluation was *"cancelled, not deferred: there is no pending Tesseract evaluation, and no future sprint owes one."* Alex authorized the install and the benchmark; Tesseract 5.4.0 and pytesseract are now on this machine. **Result: not a rout, and the finding is language-shaped.** On 61 flagged real-text pages Tesseract returned >10% more text on 13 pages and rapidocr on 4; on Portuguese prose rapidocr collapses word boundaries into unusable runs where Tesseract reads correctly, and on some graphic pages rapidocr is the better of the two. **The decisive number is the failure RATE by language: English 10.9%, Portuguese 43.7%.** On English material — 68.7% of this corpus and the majority of expected work — the shipped engine is performing acceptably and the engine is not the problem. **No engine change is ruled.** What is recorded is that the engine question belongs to non-English material, and that any future benchmark must run on a genuinely English corpus: the 61 pages were selected for failure and were 77% Portuguese, so they cannot be read as a sample of anything. | 2026-08-18 |

**One methodological correction worth carrying.** The first language reading was
taken over the FLAGGED pages and reported Portuguese-dominant. Alex challenged
it — *"most of the corpus is english text, is it not?"* — and he was right: the
corpus is 68.7% English. The flagged set is **selected for failure**, so it
over-represents whatever fails, and reading it as a sample of the corpus inverted
the conclusion. The engine looked broken for English when it is not.

## Sprint-4 kickoff rulings (Alex, 2026-08-18)

Scoped after a read-only survey of every candidate. **Every figure below was
re-verified against the code before the question was put** — the first fan-out
that was supposed to produce this survey FAILED (all five investigators errored
on worktree creation, because the session's working directory is not the repo),
and its synthesiser correctly refused to pretend otherwise. What follows rests
on a second, working survey plus direct checks.

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-41 | Sprint 4's objective | **MAKE IT SHIPPABLE TO A HUMAN.** D-38 and D-39 are already ruled and land regardless; what the sprint is FOR is getting a packaged product into Alex's hands and having him drive it. Chosen over chasing criterion 4, over closing the carried risks, and over finishing the taxonomy alone. The reasoning: Sprint 3 built a reduction feature that **no human has ever used**, `python -m dociq.selftest` covers **none** of it (measured: `bates`, `omission`, `waterfall`, `approv` and `template` appear **zero** times in `selftest.py`), and no `.exe` has been built since `sections/` came into existence. | 2026-08-18 |
| D-42 | What happens to `profile/*.yaml` in existing matter folders when D-38 stops DocIQ writing it | **TOMBSTONE RETIRED NAMES.** A name this build no longer writes stays in `_STALE_PATTERNS` permanently, marked retired, so the tool still knows how to remove it. **This is B-8's first real instance and the survey is what surfaced that:** `profile/*.yaml` is a live emitted deliverable (`pipeline.py:686`), and across the four commits that have ever touched `_STALE_PATTERNS` **no name has ever been retired** — the list has only grown. B-8 has been harmless because nothing ever triggered it; D-38 triggers it. Rejected: leaving it (B-8's first instance would arrive in a client's matter folder rather than in a document), and re-implementing the durable inventory D-32 deleted (it closes the general case and re-adds a file under `.dociq/` that governs deletion — the class that produced six generations of data-loss defects). The tombstone closes every case DocIQ can itself create, which is all of them. | 2026-08-18 |
| D-43 | The first human-driven session | **THE PACKAGED `.exe`, ON THE PETROBRAS/MODEC CORPUS.** Not the checkout: driving the checkout proves the code, driving the `.exe` proves what would be handed to a colleague — and `packaging/DocumentIQ.spec` has not been touched since 2026-08-03, so it has never been run against a tree containing `sections/`. Not MNFV first: it exercises Sprint-1/2 surface while the taxonomy barely fires on it. **The deciding reason is checkability** — every figure the screen shows on Petrobras/MODEC can be checked against a measurement already on the record (63.01% of pages placed by outline, ~70% recognized in total, ~30% kept unconditionally), so a wrong number is visible rather than merely plausible. | 2026-08-18 |

### What the survey established, and one thing it un-established

* **Criterion 4's blocker is policy, not recognition.** D-28's prefix repair is
  built and accepts every misread this corpus produces — and it **refuses to
  run**, because the misreads themselves register as extra prefixes
  (`refused_reason`: *"3 proposable Bates prefixes ('iCON', 'iiCON', 'jiCON')"*).
  MNFV's documents are mostly one page, so one misread page reads as 100%
  document coverage and becomes a second series. On exactly the hard case the
  rule cancels itself.
* **And nobody has established the ceiling is reachable.** OCR pages are at
  29/80 (36.25%); ≥99% overall needs 74/80. The claim that most residual pages
  carry a repairable token is labelled *"a prediction from measured token data"*
  in its own document, and the itemized evidence covers 22 pages. **Measuring it
  needs no code change** — the 51 residual pages are named in the committed
  artifact. That measurement should precede any decision to fund criterion 4.
* **No inter-process lock exists anywhere in `src/`** (zero hits for any locking
  primitive), and `staging_layout()` unconditionally removes `.dociq/staging/`.
  Two runs against one matter folder is undefined. Classified a CORRECTNESS risk
  rather than a claim risk, and deferred by D-41 rather than closed.
* **The one screen that blocks on a person has never been looked at.**
  `SCREENS` in `tests/test_gui_screen_states.py:350` omits `bates`, and the grid
  asserts its own completeness *against that list* — so "every screen × every
  state" passes over a hole. None of the 18 rendered PNGs is the Bates prompt.

## Sprint-3 close-out rulings (Alex, 2026-08-17)

Harvested one at a time after the sprint went green, per the standing pre-handoff
protocol. Four ratify what was built; **D-38 and D-39 are new work for Sprint 4.**

| # | Decision | Ruling | Date |
|---|---|---|---|
| D-36 | What §6's pre-run checklist describes, now that a profile's rules decide nothing | **THE TEMPLATE.** The screen lists the shipped template's families — 19, of which 11 are offerable and 8 are recognized and never offered — with each family's risk grade and its stated cost. Rejected: rendering the profile's rules marked inert (it makes the pre-run screen a museum of a deleted engine and still shows the expert nothing about what DocIQ will actually recognize), and removing the screen until Sprint 4 (it deletes the only place an omission is reviewed BEFORE a run, which is what §6 exists for). | 2026-08-17 |
| D-37 | Whether the approver belongs in the hashed run identity (A-19) | **YES.** Two runs over one folder differing only in WHO approved the omission are not byte-identical. The determinism claim becomes *same folder + same index + same approvals by the same person*. The reasoning is that the drop log names the approver, so the bytes genuinely differ, and an identity calling those runs identical would assert sameness about two records that disagree on who is answerable. Rejected: hashing the omission but not the approver, which reintroduces exactly the log-differs-identity-does-not gap A-08 was raised to close. | 2026-08-17 |
| D-38 | The profile system, whose engine D-35 deleted | **DELETE IT FROM THE PRODUCT IN SPRINT 4.** The YAML library, the setup-screen picker and the profile fields in the run record all go; one concept (the template) does the job two were doing. **Consequence accepted on the record, having been stated before the ruling: every matter folder already on disk has a run identity computed WITH its profile snapshot in it, so those runs will not reproduce byte-for-byte after the removal.** Chosen over leaving them as an inert recorded input (this sprint's state, which costs no work and leaves the product carrying two concepts) and over re-purposing the profile file to hold the matter's project names. | 2026-08-17 |
| D-39 | Where the matter's project tokens come from — 30.5% of the measured corpus's section vocabulary carries project text (`MV32 APPENDICES`, `STATUS OF PETROBRAS TQ`, `BOMESC YARD`) and no screen supplies the list | **DERIVE THEM AUTOMATICALLY FROM THE CORPUS.** Chosen over a setup-screen field and over shipping the gap disclosed. **The risk was stated before the ruling and is real** — §2 measured what an unmeasured recognizer does on this corpus, returning `FPSO ALMIRANTE BARROSO MV32` (1,017) at the top of its frequency list — but it is *bounded in a way that matters*: stripping a token can only make a section MATCH a family, and under D-34 nothing drops without a human engaging the lever, so a wrong token costs an OFFER, never a page. **Two constraints bind the Sprint-4 build:** the derivation must be deterministic, because the token list is a hashed run input (A-19); and the derived list must be SHOWN to the expert, so "DocIQ treated MV32 and PETROBRAS as project names rather than section names" is a visible statement he can correct rather than an inference. | 2026-08-17 |
| D-40 | Tier 3's instance-level evidence, lost when spans are rebuilt from stamped pages | **ACCEPT THE LOSS; THE TIER IS WHAT MATTERS.** The drop log says *"a page-class rule placed this page in 'Schedule / activity table'"* rather than *"17 dd-Mmm-yy dates on one page"*. §5.4 requires the KIND of evidence per page and that survives on every page — an expert can still distinguish "the document's own outline placed it" from "a page-class rule matched it", which §3 calls the quiet lie when it is missing. Rejected: amending the frozen `DocumentRecord` to carry spans (full fidelity, but a contract change plus the resume serializer plus the log, in a finished sprint), and recomputing the evidence at Stage 4 (a SECOND implementation of the page-class rules that would drift silently from the first). | 2026-08-17 |

### D-34 and D-35 wired, and what the wiring found (2026-08-17)

Full record: `docs/verification/sections_wiring_2026-08-17.md`.

`profiles/apply.py` is deleted. Recognition (Tiers 1 and 3) runs at extraction,
where the file is open; `walker._record` stamps `section` and `section_tier`;
Stage 4 rebuilds the spans from the stamped pages and drops only what an
`ApprovedOmission` naming a person authorizes. Measured end to end: a template
with no approvals recognizes three sections and drops nothing, and one approval
drops pages 3-4 and **stops there** — the shape the old engine ran to the end of
the document.

**A-19 raised, and it is A-08 again.** A-08 put profiles in the run identity
because they decided which pages dropped. D-34/D-35 move that decision to an
approval, so approvals became the deciding input and sat outside the identity
exactly as profiles once had. Not a hypothetical: a template ships unengaged, so
"run, engage a lever, run again" is the ORDINARY path, and those two runs
differed in their corpus and in nothing the identity could see. `RunConfig` gains
`omissions`, `project_tokens` and the template id/version; CONTRACT_VERSION
1.8.0. The claim narrows and correctly — two runs differing only in WHO approved
are no longer byte-identical, because the drop log names the approver.

**Two defects the wiring introduced and closed**, both recorded because each was
a true statement turning false one layer away from where it was edited: the index
would have printed a template id under a column headed "Omission approved by",
and widening `ReductionLever.locked` routed every recognized-never-offered
section — the weather logs, the timesheets, the manpower histograms — into the
waterfall row whose hint reads "Removed mechanically by the tool", while those
pages were kept.

**One decision taken while wiring rather than ruled, flagged for Alex.** §6's
checklist now describes the TEMPLATE rather than the profile. Rendering profile
rules there would print "DROP" beside a rule that drops nothing, on the one
screen whose purpose is approving omissions before a run commits to them.

### The three measured answers (2026-08-17)

Full record: `docs/verification/sections_2026-08-17.md`. Probe:
`tools/measure_sections.py`. Corpus: all 298 PDFs / 17,732 pages, read-only —
the page count reproduces D-12's independently-established figure exactly.

| §6 question | Answer |
|---|---|
| **Tier 1 reach** | **29.866% of documents — but 63.01% of PAGES** (11,173). The taxonomy's "40% of PDFs" was a 36-doc sample and is withdrawn everywhere it was asserted. Vocabulary: **522 distinct section families** (716 raw), too many to enumerate — templates key to a normalized family, not a list. **159 of the 522 (30.5%) carry project-identifying text** (`BOMESC YARD`, `MV32 APPENDICES`), so project tokens are stripped before matching and their list is supplied **per matter, never shipped** — D-24 forbids a template attributable to a corpus project. And the corpus's third most frequent label is **Portuguese** (`PAGINA EM BRANCO`, 61): matching is accent-folded and no template may assume English. |
| **Tier 2 feasibility** | §6's doubt **not reproduced**: offset 0 in all 106 paired lines across 25 documents, within-document spread 0. **But the check reaches only documents that do not need Tier 2** — it requires an outline as ground truth, so the ~193 documents with a TOC and no outline are structurally unreachable. Risk lowered, question open. |
| **Coverage of the rest** | **No.** Tier 3 resolves 20.66% of the 6,331 pages in unoutlined documents and leaves **79.34% resolved by nothing**. Corpus-wide the tiers recognize **~70%** of pages and keep the other **~30%** unconditionally. That is the honest ceiling on the reduction feature and should be the claim the product makes. |

**One instrument correction worth carrying.** The first run of the Tier 2 probe
paired **3 lines out of 3,484** and read as decisive evidence against building
the tier. It was a comparison bug — a TOC prints `3.1 EXECUTIVE SUMMARY` where
the outline says `EXECUTIVE SUMMARY` — and stripping leading section numbering
pairs 103. **A red result from a broken instrument is not evidence**, and this
one would have descoped a tier. The discipline that catches a green result
proving nothing has to run in both directions.

## MEASURED: the "~20 minutes per suite" claim was wrong by 4x, and it was our own doing (2026-08-14)

Timed on a verified-quiet machine, one full suite each:

| tree | full suite |
|---|---|
| pre-descope `2728c96` | **4m40s** |
| post-descope (merged) | **4m22s** |

**Two relays told Codex a single full pass exceeds ten minutes and that its
six-minute cap therefore could not see one finish. Both statements are false.**
At 4m40s the cap was adequate. What actually happened is that our own parallel
agents were saturating the machine underneath Codex's review — up to twelve
concurrent pytest processes at times — so the runs Codex could not complete, and
several we characterized as flaky, were starved by our fan-out rather than slow
by nature.

The test deletion explains **18 seconds of the gap**, not the four-fold
difference. This was contention, start to finish.

**Consequences worth carrying beyond this sprint:**

1. **Timing claims made while agents are running are worthless**, and we made
   several. Any figure quoted to a reviewer must come from a machine verified
   quiet, and must say so.
2. **We blamed the reviewer's tooling for our own load.** Codex was right not to
   count its capped run as green, and right again not to accept our explanation
   for why it capped.
3. **The offline-probe "flake" chased across three rounds was of this family** —
   an implementing agent proved it by building a six-way concurrent probe, which
   then passed 6/6, leaving the original two failures **unreproduced and
   unattributed** rather than closed. That is recorded honestly in §9.4 of
   `docs/verification/d32_descope_2026-08-06.md` and remains open.

## MERGE GATE PASSED — Codex review #2, 2026-08-14 at `57c7cc0`

**PASSED, no new findings.** D-10 designated this review the merge gate for the
whole programme. It ran **four verdict rounds plus two internal adversarial
reviews**, and every A/B finding is closed except one, which is open by ruling.

| round | findings | outcome |
|---|---|---|
| 1 | 2A / 3B / 1D | all closed |
| 2 | 2A / 2B / 1D | all closed |
| 3 | 1A / 2B | B-7 closed; A-5, B-6 moot under D-31 |
| 4 | 1A / 2B (A-8, B-9, D-3) | all closed |
| internal | F-1..F-6, F-A..F-I | closed, or moot under D-32 |

**Codex's own closing words on the last three:** A-8 closed — *"the planner now
emits file paths only… I withdraw my stronger interpretation; that was not the
original TOCTOU property."* B-9 closed — *"safe guidance is pinned three
independent ways."* D-3 closed.

**Independent verification at the passing tip:** full suite **1,392 passed, 1
skipped in 4m53s**; focused A-8/B-9 tests passed; amendment registry green;
`git diff --check` green; worktree clean.

### What passes with the merge, stated as it is

- **B-8 is OPEN and owner-accepted.** Not mitigated, not closed. A deliverable
  an older build wrote under a retired name stays in the matter folder
  permanently. Codex: *"I would not hold the merge solely to restore the removed
  inventory."* It is a live risk carried by D-32's ruling, not a solved problem.
- **Criterion 4 NOT MET** (D-29). 92.130% is a projection; the last measured
  full-corpus figure is **91.512%**. Never quote the projection flat.
- **The offline-probe failures remain unreproduced and unattributed.** Codex's
  run passing them does not close them and neither side treats it as closing
  them.
- **The publication window is WIDER than the design it replaced**, permanently
  so, and no claim is made that the new design is correct — only that it is
  small enough to enumerate.
- Never observed on a real matter: an interrupted publication. Never performed:
  a mouse-driven GUI pass, and an upload actually accepted by a Claude Project.

**Merging `build/sprint-2` to `main` requires Alex's explicit authorization.
The gate passing does not confer it and it is never inferred.**

## D-32 EXECUTED — the swap is descoped (Alex, 2026-08-06)

**The sixth generation arrived, and the rule fired.** A second adversarial
review of the widened dispatch returned **nine findings (F-A .. F-I)**, one
MEDIUM-HIGH data-loss: `classify_swap` computes `landed` at `PHASE_PUBLISHED`
and never reads it, so a completed swap whose root deliverables are then removed
externally classifies as FINISH, records a set that is not there, and **deletes
the only complete set on disk**. The old build had an analogous refusal; it was
dropped without a replacement. And **F-C is F-3 left undone for its sibling** —
the argument for removing the directory collapse was made at length while
`_STALE_PATTERNS` still named `upload_package` as a bare directory, so the same
mechanism deletes an analyst's file saved there mid-run.

Alex ruled: **execute D-32 as written.**

**Counted honestly.** The implementing agent flagged, unprompted and against its
own interest, that F-7 was self-found *inside* the fix round rather than by a new
review, and asked that the count not be settled quietly in its favour. It is not
counted. The sixth generation is F-A..F-I, found by an independent review of the
code that fixed the fifth.

**Scope of the descope, decided at execution and open to correction:** what is
removed is the **multi-phase set-aside / rollback state machine** — `classify_swap`,
the `pending → aside → publishing → published` marker protocol, the durable
`published_set.json` inventory, and the roll-back and roll-forward paths. What is
**kept**, because each passed review on its own terms and none is part of the
unsettled machinery:

- **B-1's publication gate.** A red Stage 6 must still refuse to publish. That
  finding was accepted and its fix is not what failed to converge.
- **The package's assemble-in-`incoming` order** and A-6's recover-before-cleanup,
  which the sixth review checked and found sound.
- **A-16 / A-17's residue disclosure**, to whatever extent residue remains
  possible under the simpler design.

**What this costs, stated rather than discovered later.** Sprint-1's window is
**wider**: a crash between removing the previous deliverables and writing the new
ones leaves a partly-replaced matter folder. That is a bigger hole than any of
the nine findings above. It is accepted because it is **one** hole, it is
describable in a sentence, and six reviews have now shown the alternative hides
holes rather than closing them. The release note and the Codex relay must say
this in those words — a simpler design with a larger known risk, chosen over a
complex one with a smaller unknown one.

### DONE, on `build/s2-descope` (2026-08-06)

**The rule, in one sentence:** *publication deletes the previous run's
deliverables from the matter folder and then moves each staged file onto its
final name, in that order, once — with no marker, no set-aside copy, no
inventory, and no recovery.*

**The window, stated where the ruling asked for it:** a process that dies between
the first removal and the last move leaves the matter folder holding part of two
runs' evidence, **permanently** — nothing on disk records that a publication was
in progress, and no later run detects or repairs it. On the measured corpus that
window is thousands of file operations wide, so **seconds, not milliseconds**.
~~The complete new set survives under `.dociq/staging/`~~ **FALSE — withdrawn
2026-08-14, Codex finding D-3.** A file already moved is no longer in staging,
so once publication has begun the new set survives **split between the matter
root and `.dociq/staging/`**, and staging alone cannot reconstruct the run. The
claim is true only on the REMOVAL path, before any file has moved. The crash
tests assert staging *exists*; they never asserted it was complete, so the
tests were right and the sentence describing them was not. What is true: the
remainder survives under `.dociq/staging/` and the next run discloses
having found it (`run.state_residue_before_run`), which is the only trace.

`emit/paths.py` went **1,827 → 568 lines**. Kept, each on its own terms: B-1's
publication gate (and therefore the staging directory it audits), the package's
own publish order (A-6/A-7), residue disclosure (A-16) in the narrower form
residue now takes, and criterion 7.

**Two things the scope note did not anticipate, decided at execution and open to
correction.** First, **B-8's fix is withdrawn with the inventory that carried
it** — the set-aside plan is again this build's own output patterns only, so a
deliverable an older build wrote under a retired name stays in the folder
permanently. It is disclosed in every run log and pinned by a test that asserts
the file *survives*. Second, **A-16's seam field keeps a name that no longer
describes its contents** (`RunOutcome.superseded_residue`); renaming a wired seam
field is a contract amendment this descope had no authority to make, so the
mismatch is explained at both ends and flagged rather than fixed. **No amendment
was orphaned and no registry entry was deleted.**

Full record, including everything nothing supports:
`docs/verification/d32_descope_2026-08-06.md`.

## D-32 — the swap gets ONE more generation, then it is descoped (Alex, 2026-08-06)

**The cap.** The output swap has now produced five consecutive generations of
defects: Codex rounds 1 (B-1, B-2), 2 (B-4, B-5), 3 (A-5, B-6), 4 (B-8, A-6,
A-7), and our own pre-handoff review of round 4's fix (F-1..F-6, two of them
HIGH data-loss). Alex ruled at round four to keep fixing; this ruling adds the
bound he declined then, on evidence that had not existed yet.

**Fix F-1 through F-6. If a SIXTH generation appears in this subsystem, stop
fixing.** Descope the swap to Sprint-1's write-in-place behaviour, document
every known failure mode in the register and the release note, and merge the
rest of Sprint 2 on Alex's authorization. That is a trade of a **larger,
better-hidden** risk for a **smaller, well-understood** one: Sprint-1's window
is wider — a crash mid-emit leaves a mixed folder — and it is simple enough to
reason about completely, which four rounds have shown the current design is not.

**Why the bound is drawn here rather than at "when it is correct".** The
adversarial reviewer's diagnosis is the reason: *every row the state table
enumerates is sound.* The defects land in rows the table's axes cannot express
— `staging` is binary (holds files / empty), and the aside-tree axis does not
distinguish residue from a completed swap from **this** marker's partially
completed step 1. So each round enumerates, fixes what the enumeration can see,
and the next round finds what it could not represent. A process that cannot
represent its own remaining failure modes does not converge by being run again,
and "one more round" has been the answer four times.

**What this ruling does NOT say.** It does not say the current design is wrong,
and it does not authorize descoping now. Every failure found so far requires a
Windows lock or a process death at a precise instant, and none has been observed
in a real run. The fixes in flight are close and their shapes are known. This
sets the stopping rule *before* the next round rather than after it, which is
the whole point.

**One fact that belongs beside this ruling:** `commit_staging`'s central
guarantee — the whole previous set leaves the matter root before any new file
enters — is **conditional on `published_set.json` existing**, and that file does
not exist on the first run of this build against any pre-existing matter folder.
That is every folder at rollout. It is disclosed in `run.published_set_inventory`
and must be stated plainly in the relay and the release note rather than left in
a field nobody reads.

## Sprint-2 kickoff rulings (Alex, 2026-08-01)

| D-20 | Acceptance criterion 1 — how "loads into a Claude Project" is proven | **Split the criterion along the measured reality.** Criterion 1 as written assumes a matter fits a Project's direct context; Sprint 1 measured the real corpus at ~13.9–15.2M tokens, 70–100× that. **Path B (Expert Assist / Cowork reads the matter folder from disk) is proven at full scale — all 368 documents** — and is the route the criterion's "consumed by evidence-mining without format errors" clause is discharged on. **Path A (browser upload package) is proven on a deliberately scoped subset** (date- or type-scoped) that genuinely fits, and the acceptance note states the scope rather than implying full-corpus coverage. Rejected: uploading the full corpus and counting "no size rejection" as a pass — that would rest the criterion on retrieval-mode recall over 17,732 pages, which is unmeasured and would set an expectation for the analyst the tool cannot back. Criterion 1's wording is amended in requirements to match. | 2026-08-01 |

| D-21 | The reduction waterfall's capacity line (`DIRECT_CONTEXT_TOKENS`, UNCONFIRMED since Sprint 1) | **Keep 200,000, and render it as a NAMED, SOURCED REFERENCE LINE — "Claude Project direct context" — never as a budget or a target.** The constant stays exactly where the seam put it (one named symbol, no inlined literals) so a future change is one line. The waterfall must not imply that getting under the line is the goal: D-15 already rules over-capacity the **expected** state, and D-20 makes Path B the route that does not care about the line at all. Wording on screen must let an expert who drops four section types describe *what was dropped and why*, not "reduced to fit". Rejected: making the line operator-settable (a knob whose wrong setting silently rescales every figure on screen), and removing it (guts D-14's point — the operator loses the only signal that the reduction accomplished anything). | 2026-08-01 |

| D-22 | §10 "PyInstaller single exe" vs. the bundled ONNX payload | **AMENDED to a one-folder build shipped as a zip** (`--onedir`: `DocumentIQ.exe` plus its payload, unpacked once). The bundled OCR models push the payload past ~100 MB, and `--onefile` unpacks the whole of that to a temp directory on **every** launch — multi-second cold starts, and a temp-extract-then-execute pattern that is precisely what endpoint protection on a locked-down law-firm machine quarantines. A tool that does not open at a client site has no other qualities. §10's "single exe" wording is amended with this reasoning recorded; the deliverable is one zip, which preserves the intent (one thing to hand over) without the failure mode. Deferred, not rejected: an Inno Setup installer with the D-08 icon registered — it adds an installer toolchain and a code-signing question Sprint 2 has not budgeted. | 2026-08-01 |

| D-23 | Acceptance criterion 4 — how Bates ground truth is established on MNFV | **Sequence-continuity proof over the whole set + a hand-checked stratified sample of ~100 pages.** MNFV is image-only, so every candidate ground-truth number is itself OCR of a footer stamp; a sample alone cannot see a systematic off-by-one or a document-boundary error, and a full hand-check does not scale. So: machine-verify the *structural* property over every stamped page — each document's Bates range monotonic, gapless within the document, non-overlapping across documents, contiguous across the production — which catches the whole error class; then hand-verify a stratified sample against the page images for absolute correctness. The ≥99% figure is stated **with its method**, and misses are flagged rather than silently corrected (§4). The acceptance note must state plainly that ground truth is OCR-derived and what the continuity proof does and does not establish. | 2026-08-01 |

### CORRECTION to D-13 and D-23's premise — the MNFV ground truth is not all OCR-derived (Track F, 2026-08-01)

D-13 calls the MNFV set "image-only" and D-23 builds its whole method on the
consequence: "every candidate ground-truth number is itself OCR of a footer
stamp". **That is true of part of the set and false of the larger part**, and
the correction is recorded here rather than left in a verification note because
D-23's ruling text asserts it.

`Desktop\Files for Claude\20240529` holds two different things:

| set | documents | pages | ground truth |
|---|---|---|---|
| `20240510 Initial Discl` — a standard e-discovery production, prefix `iiCON` | 2,138 | 11,561 | its own **load files** (`.OPT` / `.LFP` / `.DAT` / `.LST`) — the producing party's authoritative page-level numbering, generated when the stamps were burned in, **not** a re-reading of them. The PDFs also carry the vendor's embedded text layer, so DocIQ reads their stamps on the native path, not through OCR. |
| `Initial Disclosures` + `Supplemental` — combined PDFs, prefix `MNFV` | 16 PDFs | 2,963 | **filename ranges only** — document-level and weak. D-23's caveat applies here in full, and was measured to bite: the filenames pad to four digits (`MNFV 0919`) while the stamp burned into the page pads to five (`MNFV 00919`). |

**D-23's METHOD is unaffected and was followed as ruled** — continuity over the
whole set, plus a hand-checked stratified sample. What changes is the strength
of the resulting number: the page-level figure for the 2,138-document
production rests on authoritative, non-OCR ground truth. The two sets are
reported separately and never averaged, because the average would be the
flattering figure and the less honest one. Detail and results in
`docs/verification/track_f_sprint2_2026-08-01.md` §4.

| D-24 | Built-in profiles — should DocIQ ship any DROP rules? | **Ship STANDARD TEMPLATES keyed to PAGE TYPE, not to any corpus project (Alex, 2026-08-01).** Track D shipped no built-in profiles at all, reasoning that `SectionRule.validate()` refuses a DROP rule without a "who approved" field, so a profile in the box would be an omission decision no expert made. The reasoning is sound and the outcome is not: an analyst opening a matter gets the evidentiary guarantees and none of the reduction until somebody authors YAML. Ruling: there **should** be standard templates for what *types of pages* get dropped, and they must **not be attributable to any of the corpus projects** — no "MODEC MPR profile", no "Petrobras CER profile", because a template named after a matter implies decisions taken on that matter. ⏳ **The template content is NOT yet designed** — Alex: "we will need to figure this out." Open sub-questions for a dedicated design pass: which page types are generic enough to be safe defaults (photo logs? transmittal sheets? distribution lists?); how a template satisfies the approver check without naming an expert who never saw the matter; and whether templates arrive pre-engaged or as an explicit opt-in the checklist forces the expert through. Until that pass lands, Track D's "no profile — keep every page" remains the only built-in, which is the safe direction to be wrong in. | 2026-08-01 |

| D-25 | Acceptance criterion 4 shortfall — 91.5% against a ≥99% bar | **Close it with TARGETED FOOTER RE-OCR, not an engine swap (Alex, 2026-08-01).** Track F measured criterion 4 against the MNFV production's own load files: **593/648 = 91.512% overall, 0 wrong, 0 false positives, 55 missed** — decomposing to **100.000% on native-text pages (568/568)** and **31.250% on OCR'd pages (25/80)**. Every shortfall is an absent locator, never an incorrect one. The residue is rapidocr failing to read a small footer stamp on a whole-page pass optimized for body text. Ruling: treat the Bates stamp as **its own recognition problem** — crop the footer zone and re-OCR it at much higher resolution with settings suited to a short alphanumeric string — rather than reopening D-19. Rejected: reopening the Tesseract benchmark (would reverse a ruling one day old and cost sprint time) and conceding the criterion on scanned productions (Bates detection exists precisely for that class of matter). **Recorded plainly: this is the first concrete cost of D-19's "the shipped OCR engine has never been benchmarked against an alternative", and the targeted fix may not reach 99% either — that will be known only after it is built and measured. If it does not, D-19 is back on the table on evidence.** | 2026-08-01 |

| D-26 | Build environment — PyInstaller and the opencv mismatch | **Both authorized (Alex, 2026-08-01).** Install `pyinstaller==6.20.0` into `document-iq\.venv` and declare it in `pyproject.toml` as a build-time dependency, replacing Track F's scratch-directory `PYTHONPATH` workaround — packaging is a Codex #2 merge-gate deliverable and "reproducible from a committed spec plus a documented command" was not true while the build depended on an undocumented staging step. Also remove the stray non-headless `opencv-python` that was installed alongside `opencv-python-headless` and winning at import, so the venv matches its declaration again. That mismatch is exactly the class of gap D-11 was created to close, and the packaged build has already demonstrated the failure mode concretely: it silently produced **no OCR at all** — models present, `ocr_available()` returning True, every scanned page empty — because an import resolved differently than expected. | 2026-08-01 |

## Correction — D-23's premise was wrong (2026-08-01)

D-23 ruled the Bates ground-truth method on the stated basis that "MNFV is
image-only, so every candidate ground-truth number is itself OCR of a footer
stamp." **That premise is false.** The MNFV production is a 2,138-document set
shipping `.OPT` / `.LFP` / `.DAT` / `.LST` load files and an embedded text
layer, so its ground truth is **authoritative**, not OCR-derived — Track F
scored criterion 4 against the load files rather than against its own reading.

The **method is unaffected and stands**: whole-set sequence continuity plus a
hand-checked sample is the right shape regardless of where truth comes from,
and the continuity half earned itself immediately — it found a real defect in
the client's own production (`MNFV 2836-2899` and `MNFV 2890-2953` overlap by
10 numbers), which was flagged and not corrected. What changes is the *stated
reason*: the acceptance note must not claim ground truth is OCR-derived when it
is not, and the blind hand-check (100/100 read, 0 disagreements) is
corroboration of the load files rather than the primary source it was ruled to
be.

Recorded rather than quietly amended in place, because the ruling was made on a
factual claim about client material and the claim was checked and found wrong.

| D-27 | Schedule / activity tables — the corpus's largest lever | **Offer as a DROP lever, DEFAULT OFF (Alex, 2026-08-01).** Measured over 36 real documents / 1,535 pages / 3.34M characters: schedule and activity tables are **33.9% of the corpus text across 258 pages** — the only category whose removal changes whether a matter fits, and roughly **170× the photographs**. They are P6 activity listings pasted into progress reports, and where the native `.xer` files are already in evidence the pasted grid is a lossy render of a better source. Ruling: the template recognizes them as a section type and offers them in the checklist with that reason stated on the row, but never drops them unless the expert engages the lever. Rejected: defaulting the lever ON where schedule files are present in the matter folder (it would make a substantive evidentiary decision on a file-presence heuristic, and a pasted table that *differs* from the native file is itself evidence); and refusing to offer them at all (forfeits the only lever that materially reduces this corpus and makes the reduction feature close to cosmetic). | 2026-08-01 |

### OUTCOME of D-25 — the targeted fix was built, and it does NOT close criterion 4 (2026-08-01)

D-25 ruled targeted footer re-OCR and recorded that "the targeted fix may not
reach 99% either — that will be known only after it is built and measured. If it
does not, D-19 is back on the table on evidence."

**It was built and measured. It does not, and here is the evidence.**

The pass works as ruled: on pages where the whole-page recognition returned
nothing, a 400 dpi tiled crop of the physical stamp band returns a reading. But
the reading is wrong in one specific, repeatable way — **rapidocr reads this
production's stamp DIGITS correctly and cannot resolve its PREFIX.** It returns
`iCON004926`, `jiCON004926`, `liCON002291`, `TiCON005000` for a stamp that reads
`iiCON004926`. Measured over pages drawn from the baseline's own miss list: at
400 dpi, exact recovery is **1 of 12** and **1 of 10** on two independent
subsets, with the six digits correct nearly every time.

**It is not a resolution problem, a cropping problem or a preprocessing
problem**, and each was tested rather than assumed: 600 dpi and 800 dpi score
*below* 400; widening the detector's box (`unclip_ratio` 2.2 and 3.0,
`box_thresh` 0.3) recovers nothing; Otsu binarization gains a little on the
prefix and truncates a digit run elsewhere. It is the recognition model.

That makes this the first hard, page-level cost of D-19's "never benchmarked
against an alternative on this corpus", and **D-19 is therefore back on the
table on evidence, exactly as D-25 provided for.**

**One alternative would close it without reopening D-19, and it needs a
ruling.** A confirmed production's prefix carries no per-page information — every
page has the same one — so a recovered token whose digits, digit width,
separator and suffix match the confirmed format exactly, and whose prefix is a
near-miss of it, could be normalized to the confirmed prefix. It could not point
at a different page. It was **not** done unilaterally: §4 requires misses to be
flagged rather than silently corrected, and `bates.py` deliberately holds that
`iiCON` and `IICON` are two formats and neither is applied to the other's pages.

Full method, the five defects the work found and fixed, the cost measurements,
and — importantly — the two measurements that did NOT complete (the harness
after-number and the Petrobras negative control, both blocked by machine
contention, both with their commands written out) are in
`docs/verification/bates_d25_2026-08-01.md`.

## Measured: where the tokens actually are, and what recognizes them (2026-08-01)

Design pass for D-24, over 36 documents / 1,535 pages / 3,337,999 characters of
the real record. Full analysis in `docs/design/section_taxonomy.md`.

| category (deterministically detectable) | pages | share of text |
|---|---:|---:|
| narrative & everything else | 1,140 | 52.5% |
| **schedule / activity tables** | 258 | **33.9%** |
| page furniture (repeated header/footer lines) | — | 8.0% |
| table of contents | 65 | 5.4% |
| photo / figure / divider pages | 54 | **0.2%** |
| empty / image-only | 18 | 0.0% |

**Two results that change the design.**

**Photographs are worth 0.2%, not the headline saving.** The Sprint-1 mockups
advertise "Photo logs" as the largest expert lever at −2.49M tokens; that is
wrong by about two orders of magnitude. A photo page carries almost no *text*,
and tokens come from text. Photo logs are a **page-count** lever, not a token
lever — and Path B, which D-20 makes the primary route, does not care about page
count. The waterfall must stop showing a token saving the corpus cannot support.

**A heading regex finds letterhead, not sections.** Matching heading-shaped
lines returns, in frequency order, `FPSO ALMIRANTE BARROSO MV32` (1,017),
`PETROBRAS` (981), `WEEKLY PROGRESS REPORT NO. #` (320), then document and
revision numbers. The obvious recognition mechanism is **excluded on measurement**
— it would have looked reasonable, passed review, and silently dropped the wrong
pages.

**What works instead: the document's own outline.** ~~40% of the PDFs~~
**CORRECTED 2026-08-17 — 29.866% (89 of 298) on the full corpus; the 40% came
from this pass's 36-document sample. The figure to carry is pages, not
documents: outlined documents are the large ones, so the tier places 11,174
pages, 63.016% of the corpus.** The PDFs that carry them carry PDF
bookmarks with a real section vocabulary — `EXECUTIVE SUMMARY`, `PROGRESS
PHOTOS`, `HSE`, `CRITICAL PATH NARRATIVE`, `APPENDICES`, `OVERALL PROGRESS
S-CURVE`. Where an outline exists the section→page map is a **lookup, not an
inference**, and it is the document's own statement about itself. Recognition is
therefore tiered — outline → the document's own TOC → measurable page-class rules
→ expert-entered page ranges — with the tier recorded per page, because the tiers
are not equally strong and rendering them identically would be this feature's
quiet lie.

**Honest consequence:** the real reduction story on this corpus is furniture and
TOC (13.4%, safe, largely automatic) plus schedule tables (33.9%, the expert's
call under D-27). Everything else is a rounding error. That is a smaller and more
defensible claim than the mockups make, and it is the claim the product should
make.

| D-28 | Bates prefix normalization vs. reopening D-19 | **Normalize ONLY where the matter has exactly ONE confirmed prefix (Alex, 2026-08-02).** D-25's targeted footer re-OCR was built and **did not close criterion 4** — 91.512% unchanged. The wall is precise and was characterized page by page: rapidocr **reads the digits correctly and cannot resolve the `ii` prefix**, returning `iCON004926`, `jiCON004926`, `liCON002291`, `TiCON005000` for `iiCON…`. Exact recovery at 400 dpi is **1 in 12**; 600 and 800 dpi score *below* 400; detector-box widening scores 0 of 10. Ruling: repair the prefix when digits, digit width, separator and suffix match the confirmed format exactly and only a near-miss prefix differs — **and only when the matter carries exactly one confirmed prefix.** On a multi-prefix production, refuse outright and flag as today. The third condition is the ruling: it makes the wrong-series failure **structurally impossible** rather than merely unlikely, and the risk is concrete rather than theoretical — Track F found the MNFV set carries three prefix renderings, and a page filed under the wrong series is a locator an expert cites verbatim and cannot defend. Normalization is **disclosed, never silent**: §4's "flagged, not silently corrected" stands as the rule and this is a narrow ruled exception, so every repaired locator is recorded and distinguishable from a directly-read one. **Consequence to state rather than bury: if MNFV's acceptance subset is multi-prefix, D-28 refuses on it and criterion 4 remains NOT MET on the acceptance corpus** — the criterion would then be met on single-series matters and open on the hard case. D-19 was considered and not reopened; Tesseract stays written off, and the "never benchmarked against an alternative" liability recorded in D-19 now has its **first concrete page-level cost** on the record. | 2026-08-02 |

### OUTCOME of D-28 — built as ruled; the gate decides the acceptance corpus (2026-08-02)

D-28 is implemented in `dociq.identify.bates` with all three ruled conditions
plus a fourth that follows from where the damage comes from, and the whole thing
is reachable only through `apply_bates_reported`, which returns the disclosure.

**The distance rule, written so an expert can apply it by hand.** A read prefix
is a near miss of the confirmed prefix when EXACTLY ONE of these holds:

* **substitution** — same length, differing at exactly one position, and the two
  characters there are in the same stated confusable group (`jiCON` for
  `iiCON`; the first group is thin verticals `i I j J l L 1 | ! t T f r`,
  which is the class this corpus produced);
* **a doubled character read as single** — the read is the confirmed prefix with
  one character deleted, and that character was identical to its neighbour
  (`iCON` for `iiCON`);
* **a single character read as doubled** — the same in the other direction.

Refused: two or more edits; any edit touching a **digit** (with a separator-less
format the prefix abuts the number, and collapsing `iiCON0` to `iiCON` would
move a digit out of a seven-digit number and produce a locator for a page that
does not exist); an insertion or deletion that is not a doubling; and **a pure
case change** — `iiCON` and `IICON` are two formats by deliberate rule elsewhere
in this module, and repair must not fold them back together through a side door.

**Three defects were found by writing the tests.** The case-only acceptance
above was one. The second: a caller that streams documents one at a time — the
acceptance harness does, to bound memory — silently asked the single-prefix gate
about ONE DOCUMENT rather than the matter, which is exactly how a partial view
reports "one prefix" for a matter that has four; the census is now an explicit
parameter and the harness computes it over the whole sample. The third: the
census uses the same grammar as detection, and that grammar reads `sheet 137` as
prefix `sheet`, so ordinary numbered page text can register as a second
"prefix" and switch repair off. That is the conservative direction and it is
left as it is, but it is recorded because an operator reading the refusal should
not be surprised by a prefix that is an English word.

**The gate is what decides the acceptance corpus, and the answer is measured
rather than argued** — see `docs/verification/bates_d25_2026-08-01.md` §3 for
the census over the MNFV subset and what criterion 4 does as a result.

## Acceptance criteria 1 and 8 — DISCHARGED on the real corpus (2026-08-02)

One full-corpus run from scratch through `RealPipeline` (what the GUI calls),
shipped defaults, no environment overrides, not resumed.

- **6,182.4 s = 103.0 min**; 368 documents, 7 listed-only (`.doc`, per D-02)
- **18,556 pages in = 18,556 kept + 0 dropped — zero discrepancy**
- 17,266,810 pre-tokens / 50,251,852 chars; `corpus_sha256 b326d92e…`
- Stages 1–2 = **99.70%** of the run; everything DocIQ adds after extraction = **18.5 s**
- **Path B**: all four deliverables found in place, no rearrangement; §7's format
  contract asserted over the whole corpus — 18,556 markers parsed (equal to
  `pages_in`), `sources.json` resolving for all 368 — **zero format errors**.
- **Path A**: whole-record package 371 files / 51.2 MB, plus a scoped subset
  chosen through the GUI's own scope model — **15 of 368 documents, 0.57 MB,
  154–168K tokens**, against 206 date windows measured of which 14 fit.

**The gap found on the way: amendment A-12 was raised by Track D *and* Track E
and applied by neither.** `RealPipeline` had no `matter_layout_note` and no
`build_package`, so Path A's button was permanently disabled behind its own
"this pipeline does not offer it" message and Path B showed the mock's words.
Both were built before the criteria could be discharged. §8's "only the
sanctioned files are uploaded" rule was implemented and never checked; it now
raises. A subset package would have carried the whole matter's `sources.json`
naming 353 documents that resolve to nothing, and printed the **whole corpus's**
token figure in a 15-document README — where the capacity sentence derives from
it, so the error would have arrived as advice.

**NOT proven, and not to be written up as if it were:** *"accepted by a Claude
Project" was never observed.* Uploading is a network action and nothing was
uploaded; file types, sizes, count, structure and the README are proven, and
that half needs a person with a browser. The 30 MB per-file limit is an
assumption; the file-count limit is not enforced and says so. The 103-minute
wall clock is an **upper bound** — another OCR job held the machine throughout —
so a clean idle-machine figure still does not exist. Expert Assist itself was not
run against the folder: the format contract was proven, not the skill. One run,
so no determinism claim rests on it.

**Open, deliberately not fixed:** the shipped 3,600 s per-file timeout fired on
**six** documents, not the two previously recorded, and all six were recovered in
full by the serial re-read. That makes it **load-dependent** and points at the
extraction pool rather than at the files. The default was not raised — the root
cause is unidentified, the right value is unknown, and it is a hashed
run-identity input under A-04, so it is a ruling rather than a side effect of an
acceptance note.

| D-29 | Acceptance criterion 4 — final disposition for Sprint 2 | **SHIP AS NOT MET, carried into Codex review #2 as a known open item (Alex, 2026-08-03).** Every avenue short of changing the OCR engine has been built and run. **Read the composition of the headline figure before quoting it:** **597/648 = 92.130% is a PROJECTION, not a measurement.** It is `568 + 29`, where **568/568 native is Track F's earlier full-corpus measurement** and **29/80 OCR'd = 36.250% is measured** in `docs/verification/artifacts/bates_after_2026-08-02.json` over a deliberately OCR-heavy 61-document / 122-page subset (whose own headline accuracy is 58.197% and is **not** comparable to a full-corpus figure). The subset carries every page that can move — its OCR denominator, 80, equals the full corpus's — which is what makes the arithmetic sound, and it is still arithmetic. The last end-to-end **measured** full-corpus number remains Track F's **593/648 = 91.512%**. Constant across every variant: **0 wrong, 0 false positives.** D-25's band pass recovered 4 pages. D-28's repair **refused on the acceptance corpus exactly as its gate was designed to** — MNFV carries three proposable prefixes (`iCON`, `iiCON`, `jiCON`). The limitation: **on a scanned production an expert gets a locator on roughly a third of OCR'd pages, and never a wrong one.** ⚠️ **And read this next to it:** at the time D-29 was ruled, the figure **through the shipped GUI was 0%** — §4 Stage 3's operator confirmation had never been built, so the format never reached CONFIRMED and no page received a locator. **CLOSED 2026-08-03** by the A-14 confirmation screen; measured on a real MNFV subset (10 documents / 369 pages) through `RealPipeline`: **0.000% before, 88.889% after (328 pages)**. That is a locator-COVERAGE figure for one subset and is **not** comparable to the 92.130% accuracy projection above. D-19's Tesseract benchmark was offered and declined twice; the "never benchmarked" liability stands with a measured page-level cost attached. | 2026-08-03 |
| D-30 | Criterion 6 — a whole pipeline run creates a child process, and the probe that was supposed to catch it never said so | **PERMIT THAT ONE CALL, NARROWLY AND BY NAME (Alex, 2026-08-04).** For three review rounds `test_no_fetch_client_is_loaded_by_a_WHOLE_PIPELINE_RUN` failed intermittently and was reported to Codex as an unexplained **criterion-6 outbound risk**. It was not one. The probe printed a COUNT of guard attempts and threw away the stacks `NetworkGuard` records for every one — so it folded the socket guard and the child-process guard into a single number and labelled the sum "outbound". Measured 2026-08-04 with the stacks retained, 75 probe runs across three concurrent loops: **12 tripped, 84 attempts, every one of them `subprocess.Popen('ver', shell=True)`, and `ATTEMPTS_NET` was 0 in every single run.** It is `platform.uname()`'s one-per-interpreter Windows version probe, reached transitively — `extract.ocr_model_dir()` imports `rapidocr_onnxruntime`, which imports `onnxruntime`, which calls `platform.system()` at import time. Ruling: permit **exactly that call**, as a named exemption carrying its reason (`offline.PERMITTED_SPAWNS`), and keep every other process creation raising. The permission is matched **by identity, not by category** — this entry point, this exact command string, `shell=True`, called from `_syscmd_ver` in the standard library's own `platform.py`, within four frames. Rejected explicitly: "allow spawns during import", "allow short commands", "allow anything from site-packages" — each readmits the whole class the child-process guard was added for. The guard's founding argument is unchanged and stays in the code: a spawned child is an execution the guard can no longer observe. **Criterion 6's claim becomes more specific, not weaker** — it now reads "no network attempts, and no process creation except one named Windows version probe inside a dependency's import, disclosed by name", and that sentence lives in `offline.CRITERION_6_CLAIM` so the code and the documents cannot drift. A permitted spawn is **recorded with its stack** in `guard.exempted` and named in `guard.render()` even on a clean report, because a permission nobody can see is indistinguishable from a hole. If the exemption ever stops matching it must **fail, not widen**: `tests/test_offline.py` perturbs each of the six identity components in turn and proves every one is load-bearing. | 2026-08-04 |

## Bates: the negative control, and what closed the merge gate (2026-08-03)

The merge gate on the Bates work was never the accuracy number — it was whether
raising footer OCR resolution and permitting prefix repair would start
**inventing** stamps on unstamped material. Measured over the full Petrobras
corpus, **298 documents / 17,732 pages**: `(none proposed — CORRECT; 450
stamp-shaped lines seen, none clearing the 50% per-document bar)`,
**0 false positives, 100.0%**. That is the property §4's "absence is normal, not
an error" depends on, and it survived both changes.

**Evidence, committed rather than asserted.** Both runs' machine output is in
the repository: `docs/verification/artifacts/bates_negative_control_2026-08-02.json`
and `bates_after_2026-08-02.json`. An earlier version of these two sections
stated the results while the JSON sat untracked in a worktree and the
verification note still read "did not complete" — so the register asserted
figures the repository could not support. The numbers were real and the
evidence was not landed, which is indistinguishable from the numbers being
invented by anyone reading the repo. Caught by the rehearsal review in one
grep, which is exactly how the external reviewer would have found it.

**D-28's gate fired on real material rather than in a test.** A near-miss prefix
counts toward the single-prefix census — twenty one-page documents misread as
`jiCON…` register as a *second* prefix — so a matter that OCR has confused into
looking multi-series refuses repair. That is the ruling working, not an
oversight, and it is the reason the repair could never have quietly closed the
gap on this corpus.

Three defects were found while writing the tests for it, one of which is worth
keeping: **the single-prefix gate initially asked its question about ONE
DOCUMENT**, which reports "one prefix" for a matter carrying four. The safety
condition would have been decoration precisely where it mattered. The census is
now computed matter-wide and passed in explicitly.

| D-31 | The publish/swap design — patch the fourth window or remove the class (NON-CONVERGENCE) | **REDESIGN TO DELETE-LAST (Alex, 2026-08-05).** Invoked under the standing non-convergence rule, one round later than the rule allows. Codex review #2 has now run three fix rounds, and **each round found a new defect inside the previous round's fix**, all in one subsystem and all one class: *a destructive filesystem step that cannot be proven complete when antivirus, a scanner, or Windows delete-on-close interferes.* Round 1 → B-1/B-2 (unconditional publish; permissive marker read). Round 2 → B-4/B-5 (unproven `rmtree`; diagnosis missing from the durable log). Round 3 → **B-6** (a marker whose `unlink` returned but whose name survived authorizes the next recovery to delete the newly published set), **A-5** (a partly-deleted backup renamed back and reported to the operator as "intact"), B-7 (log projection). Every fix was correct and every fix opened the next window, because **the design deletes before it publishes, so every failure mode is "half-deleted".** Ruling: stop defending windows and make them unreachable. **Never delete before publishing** — build the new set under a staging name, **rename** the current set aside, **rename** the new set into place, and only then delete what was moved aside. The substitution that carries the design is **rename in place of delete**: a rename on one volume either happened or did not, and its outcome is readable from the names on disk, whereas a delete under lock is neither provable nor reversible. A crash or a blocked delete then leaves a clearly-named stale folder **beside a complete published set** — never a mixture, and never a destructively-modified backup presented as intact. A-5 and B-6 stop being reachable rather than being defended against. Rejected: fixing the three findings as filed (the last three rounds are the evidence for what happens next), and descoping the hardening with the windows disclosed (this is the code that decides whether an expert's matter folder holds one run's evidence or two runs mixed). **Implementation note, 2026-08-06 (Codex review #2, third fix round, B-8):** the ruling is unchanged and the first implementation of it did NOT meet it. "Rename the current set aside" was implemented as "rename aside the names this build's output patterns enumerate", which is not the current set: a deliverable an older build wrote under a retired name either survived a successful swap or was moved aside lazily, after new files had already landed. The plan is now built from a durable inventory of what the last run actually published (`.dociq/published_set.json`), and the publish phase clears every destination in a complete pass before renaming anything in. Enumerating the swap's persistent states backwards, as that round's merge condition required, found two more states whose next step destroyed a complete set. See `docs/verification/codex_r4_inventory_2026-08-06.md`. | 2026-08-05 |

## Sprint-1 verification log

**Track B master-index robustness (2026-07-30).** The Track B critic found a
High-severity defect: a negative `Original Sort` value loaded cleanly into a
`MasterIndexRow` but violated `DocId`'s `base >= 0` requirement at assignment
time, raising an unhandled `ContractViolation` that named neither the offending
row nor the file — taking down identifier assignment for *every* document in the
corpus, not just the bad row. Fixed at `5eb1f7a` (negative sort treated as "no
usable value": skipped with a warning, row reconciles as index-only), with a
regression test confirmed to go red on `a78f1b5`.

The critic could not test this against the real index, correctly refusing to
touch client data. Audited separately: the real Project 495 index is **clean** —
9,259 rows, a perfect 1..9,259 sequence, zero non-numeric, zero negative, zero
duplicate values. So the builder's "9,698 IDs, 0 collisions" claim is genuine,
but it passed *because the file happened to be clean*, not because the code was
robust to a dirty one. Recorded because it is a textbook instance of "the corpus
doesn't exercise it selects nothing": the fix is warranted by the failure being
loud and total, not by evidence from this corpus.

**Sprint-1 integration (2026-07-31).** The stand-in emitter `verify/probe_emit.py`
is deleted and the determinism proof re-run against the emitters that ship: 30
runs, 30 distinct `PYTHONHASHSEED` values, subprocess per run, **1 distinct
corpus hash, 0 diffs, 0 failures**, and the harness watched going red under three
injected-nondeterminism probes. Seven defects found and closed at the seam, each
with a test proven red beforehand — the un-remapped `parent_doc_id`, D-04's
renumbering check crying wolf on duplicate content, renumbering warnings inside
the hashed log content, a re-run inheriting the previous run's residue, a corpus
that never exercised email-attachment expansion, Stage 3 proposing a Bates format
on the set D-13 designates as the negative case, and a run that skipped OCR still
recording that it had used rapidocr. **One finding is OPEN and material:** a
9 MB PowerPoint extracted as 35 pages on one full-corpus run and failed on
another, so the byte-identical claim is demonstrated on the fixture corpus and
is **not** demonstrated on the real one. Full account in
`docs/verification/sprint1_integration_2026-07-31.md`.

**A note on thread configuration, measured rather than assumed (2026-07-31).**
Track A recorded thread oversubscription as an unquantified hypothesis. It was
partly tested during the full-corpus run: the shipped defaults put **173 OS
threads** on a 32-core box at **~12.5 cores busy**. Reducing to 4 document
workers and 6 OCR page workers made throughput *worse* — 142 threads at **~2
cores busy** — so the naive "pin the threads" remedy is refuted for this
workload, and the run was returned to the defaults. What limits throughput here
is not yet identified; it is a Sprint-2 performance question, and the one thing
now established is that fewer workers is not the answer.

## Measured corpus token load (full corpus, 2026-07-30)

> **CORRECTED 2026-07-31 (Codex review #1, finding B-6).** This section
> originally called the pre-token count a *hard lower bound* on token count for
> any byte-level BPE tokenizer, and treated it as refuting D-03. **Both claims
> were overstated and are withdrawn.** The correction is at the foot of this
> section; the measurements themselves are unchanged and still stand.

Measured over **all 298 PDFs / 17,732 pages** of the real MODEC/Petrobras MPR
corpus using Track B's pre-token proxy (`verify/tokens.measure`):

| quantity | measured |
|---|---|
| characters | 49,031,833 |
| **pre-tokens (DocIQ's own split — see the correction below)** | **19,388,495** |
| density | 2.53 chars/pre-token |
| per page | 2,765 chars / 1,093 pre-tokens |

**This is ~6× the requirements' 3.4M assumption (§1) and ~97× the 200K
direct-context working figure.** The consequence is strategic and should not be
softened: **no combination of reductions brings this record into direct
context.** A 90% reduction still leaves ~2M tokens, 10× over. Path B (Claude
reading the matter folder from disk) is therefore not merely the *recommended*
route for forensic matters — at this scale it is the only viable one, and the
UI must treat direct-context capacity as an aspiration that this class of matter
will not meet. This strengthens D-15 rather than contradicting it.

**SUPERSEDED FOR ANY STATEMENT ABOUT THE DELIVERABLE (2026-07-31).** The first
full pipeline run measured **17,252,003 pre-tokens over 50,190,410 characters**
of its own emitted page text across all 368 documents (2.91 chars/pre-token),
and 17,380,982 over 50,598,897 for `clean_text/` including page markers. More
characters, 11% fewer pre-tokens — because the two figures measure **different
text**, not because the estimator changed. The figure above came from
`tools/calibrate_tokens.py`, which reads with **PyMuPDF `get_text()`**, skips
whitespace-only pages, applies no normalization, runs no OCR and covers the 298
PDFs only. On 131 identical pages, PyMuPDF yields 16.7% more pre-tokens than the
pypdf text DocIQ actually extracts, and contract normalization removes about 5%
more. Use the pipeline's number for the corpus DocIQ ships; the figure above
remains valid as what the source PDFs contain under a different reader. Detail
in `docs/verification/sprint1_integration_2026-07-31.md` §5.

Every token figure in the Sprint-1 UI mockups (3.4M → 850K) remains known to be
far too small and must not be carried into the build as if measured.

### CORRECTION — the "19.4M token floor" and the D-03 refutation (2026-07-31)

Codex review #1 finding B-6 is accepted in full. Two things this section
asserted are not supported by the evidence:

**1. There is no 19,388,495-token floor.** The argument was that a byte-level
BPE tokenizer cannot merge across a pre-token boundary, so it cannot emit fewer
tokens than the text has pre-tokens. That holds for a tokenizer's **own**
pre-tokenization. It does not hold for boundaries DocIQ's approximate regex
invented: `PRETOKEN_RE` splits digit runs every three digits, and a real
tokenizer that keeps longer digit runs together merges straight across those
splits and emits fewer tokens than DocIQ counted pre-tokens. The corpus is
**13% digits**, so this is where the material actually is, not a corner case.

19,388,495 is a **pre-token count under DocIQ's own split** — a characterization
of the text's structure, not a bound on any tokenizer's output.

**The one bound that does survive** is the ceiling: `tokens <= UTF-8 bytes`,
because a byte-level vocabulary always contains single-byte fallbacks. That
holds for any such tokenizer and DocIQ still asserts it.

**2. D-03 is NOT established as refuted, and its status returns to RULED.** With
the assumed allowance for coarser pre-tokenization (0.70–1.60 tokens per DocIQ
pre-token, both assumed and both stated in `verify/tokens.ASSUMPTIONS`), 2.53
chars/pre-token implies roughly **1.58–3.61 chars/token** — which *overlaps*
D-03's ruled 3.30–3.60 band. At the coarse end the corpus lands near 3.5
chars/token, inside the band. The same arithmetic on the 40-PDF sample (3.03)
and on the pipeline's own emitted text (2.91) also overlaps.

What survives, and is worth keeping: this material is far denser than ordinary
prose (4.4–4.5 chars/pre-token), so D-03's band sits at the **coarse end** of
what the structure allows rather than in the middle of it, and a figure built on
the band should be read as an optimistic member of a wide range. That is a
characterization, not a refutation.

**3. The strategic conclusion is unchanged and does not depend on the withdrawn
claims.** Even at the top of the ruled band (3.60 chars/token) the corpus is
~13.6M tokens, ~68× the 200K direct-context working figure; a 90% reduction
still leaves ~1.4M, ~7× over. **No combination of reductions brings this record
into direct context.** Path B (Claude reading the matter folder from disk)
remains the only viable route at this scale, and D-15 stands.

**4. What is needed to settle it.** Someone with network access must count real
Claude tokens on a sample of this material. Until then every DocIQ token figure
is an estimate under stated assumptions, and the deliverables say so — the
processing log carries the assumptions verbatim, the run summary PDF names the
method that run used, and the GUI no longer renders "tokens at least".

## §10 restated against a completed full-corpus run (2026-07-31)

The first end-to-end run of the whole D-12 corpus finished: **368 documents,
18,521 pages, page accounting reconciling to zero discrepancy** (acceptance
criterion 2, on real material, for the first time). Measured:

| | measured |
|---|---|
| walk + extract (Stages 1-2) | 2,848.5 s — **99.1% of the run** |
| everything else — Bates, Doc IDs, reconciliation, classification, all of §7 and §8, the accounting gate, the hash manifest | **25.7 s combined** |
| same corpus with OCR disabled, from scratch, idle machine | **3,046.7 s (50.8 min)** |
| OCR's share, over the identical first 62 documents both ways | **≈ 2.0–2.3× — OCR roughly doubles extraction, for 2.2% of the pages** |

A clean from-scratch OCR-on wall clock is **not** established (the completing run
resumed 62 documents from an interrupted first attempt); ≈100 minutes is the best
available figure and is an upper bound. §10's "under 60 minutes" is not met and
is not restated as a general target until a clean run exists. Two documents also
exceeded the shipped 3,600 s per-file timeout and would have been abandoned —
loudly, never silently — so that default is too tight for this corpus.

The consequence for where effort goes is unambiguous: **optimizing anything but
extraction is optimizing 0.9% of the run.**

## §10 measured again, from scratch, WITH OCR (2026-08-02)

The acceptance run for criteria 1 and 8 is the first completed **from-scratch**
full-corpus run with OCR enabled. It bears on three things this register
asserts, and they are corrected here rather than left to be found in a
verification note.

| | previous entry | this run |
|---|---|---|
| documents / pages | 368 / 18,521 | **368 / 18,556** |
| from-scratch OCR-on wall clock | *"not established"*; ≈100 min an upper bound | **6,182.4 s = 103.0 min** |
| everything after extraction | 25.7 s | **18.5 s (0.30% of the run)** |
| documents exceeding the 3,600 s per-file limit | 2 | **6** |

**The wall clock is still not an idle-machine figure.** Another agent's OCR job
and repeated `pytest` processes ran on the same box throughout; sampled CPU load
was 100% for most of the window. 103.0 minutes is what this corpus cost under
contention, so it **corroborates** the ≈100-minute upper bound rather than
replacing it with a rate. §10's 60-minute target remains missed and is still not
restated as a general target.

**The per-file timeout is load-dependent, which is more than "too tight".** Two
documents crossed it on an idle machine and six on a contended one, and all six
were **recovered in full by the serial re-read** (228, 222, 186, 189, 191 and
187 pages, "no degradation"). That the same files succeed alone and fail in the
pool points at the extraction pool rather than at the files, which is the
Sprint-2 performance question the register already records as unidentified. The
default was deliberately **not** changed on this evidence: it is a hashed
run-identity input (A-04), the right value is unknown, and picking one from the
contended case would be picking the wrong one. Reasoning recorded in
`docs/verification/acceptance_1_8_2026-08-01.md` §9.3 so it can be overturned.

**The 35-page difference is consistent with the open PowerPoint finding and does
not close it.** Sprint-1 recorded "a 9 MB PowerPoint extracted as 35 pages on
one full-corpus run and failed on another"; this run's page count is exactly 35
higher and all 17 `.pptx` documents processed `Full`. The earlier run's
per-document counts are not in hand, so the coincidence of the number is the
whole of the evidence. **The byte-identical claim is still not demonstrated on
the real corpus.**

**One document failed and it is the document's fault.**
`Weekly Progress Reports/Topside Weekly Progress Report/CER-1-345.docx` failed in
the pool *and* on the serial re-read — its content sniffs as a zip-family
container that is not a readable Word file. Recorded `Failed` in the index.

## Acceptance criteria 1 and 8 — discharged (2026-08-02)

Both discharged in `docs/verification/acceptance_1_8_2026-08-01.md`, on
amendment A-12, which Track D and Track E had both raised and neither had
applied — **no upload package had ever been built**.

* **Criterion 1, Path B — proven at full scale.** All 368 documents;
  `expert_assist_layout` checked the folder on disk and found all four
  deliverables where Expert Assist reads them, with no rearrangement; the §7
  format contract was then asserted over the whole corpus — 18,556 markers
  parsed (equal to `pages_in`), `sources.json` resolving for every document,
  **zero format errors**.
* **Criterion 1, Path A — proven on a stated subset.** 206 date windows
  measured, 14 fit the 200,000-token reference line, the widest taken: 15 of 368
  documents, 154–168K tokens. The widest *non*-fitting window is 189 documents
  at 6.4–6.9M tokens, ~32–35× the line — D-20's premise, measured on this
  corpus.
* **Criterion 8 — proven as far as an offline tool can, and no further.** Both
  packages built from the real run and inspected; only `.txt` / `.json` / `.csv`
  present; largest file 1.05 MB (whole record) and 77 KB (subset) against a
  30 MB assumption; §8's "only the sanctioned files" rule now **raises** rather
  than being merely implemented. **"Accepted by a Claude Project" was NOT
  observed** — uploading is a network action Principle 4 forbids and §12
  excludes. That half of criterion 8 needs a person with a browser, and the note
  says so rather than claiming it.

## Corpus reality vs. the spec's assumption (recorded 2026-07-30)

The requirements' motivating figures (§1: "38 MODEC MPRs at ~20 MB / ~150 pages
each"; §10 performance target: "~5,700 pages with ~50% scanned in under 60
minutes") do not match the corpus that actually exists:

| | spec assumption | measured |
|---|---|---|
| documents | 38 MPRs | 298 PDF + 53 DOCX + 17 PPTX + 7 DOC |
| PDF pages | ~5,700 | 17,732 |
| scanned share | ~50% | 2.6% (461 pages) |

Consequences carried into the build rather than left implicit: the OCR-dominated
performance target is far easier than specified (461 pages to OCR, not ~2,850),
but the corpus is **3× larger in page count**, so the non-OCR path — extraction,
hashing, accounting, emit — is the real performance risk, not OCR. The §10
target should be restated against measured numbers once Sprint 1 has a timed
end-to-end run; it is not amended here on prediction.

## Amendments to requirements_v1.0 implied by these rulings

- §3 Tier-1 table: "Local OCR (Tesseract)" → "Local OCR (rapidocr, ONNX; per-page confidence recorded)" subject to the D-01 bake-off.
- §3 Tier-1 table: DOC moves to Tier 2 (listed + remediation hint) for v1.
- §10 stack line: Tesseract 5 → rapidocr_onnxruntime (+ PyMuPDF rasterization), pending bake-off.

These amendments will be folded into a requirements v1.1 once D-04 is ruled.
