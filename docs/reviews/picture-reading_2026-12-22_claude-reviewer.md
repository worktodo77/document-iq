# Independent review of DocIQ commit 9206103 (D-60 / D-77 rebuild), against parent 4105aac

**Verdict: not clean.** 3 A, 5 B, 5 C. The answer to the core question is **yes**: a page with a text layer can still lose words shown in a picture, with status FULL and either no note or a false one. All seven round-4 findings are fixed on the inputs that raised them. All three A findings also exist at 4105aac, so they are holes this commit did not close, not regressions. B1 is new in this commit.

Method: read-only on the repositories. All runs used `git archive` copies (`review5/new` = 9206103, `review5/old` = 4105aac), synthetic PDFs only, and the project venv (PyMuPDF 1.28.0, pypdf 6.14.2, rapidocr 1.2.3). `lib.py` asserts that the imported `extract.py` is the copy. File and line references are to `src/dociq/ingest/extract.py` unless stated. Everything below was **run** unless marked "reasoned".

## A findings

### A1. A picture that is the glyph of a Type 3 font is never seen
- **Where:** lines 883-978 (`_ImageDraws` overrides image, clip-image, mask and tile calls, but no text call); consumed at 2102-2106.
- **Input:** a page with the 53-character stamp in Helvetica, plus one Type 3 character whose glyph procedure draws a full-page scan. A 1-bit stencil (`d1`) and a gray image (`d0`) behave the same.
- **Expected:** read, or marked. **Actual:** NATIVE, FULL, page notes `()`, document notes empty, on both settings. The page's own rendering, given to the same OCR function, reads "NOTICE OF DELAY 14 COMPLETION LATE 21 DAYS CLAIM UNDER CLAUSE 8".
- **Cause:** MuPDF hands these glyphs to the device as text. D-60's test never fires, because the picture is not in the list it checks.
- **Reach:** some PDF producers store scanned or bitmap lettering as Type 3 image glyphs. I did not measure how common that is. If the glyphs are ordinary single letters with a correct encoding, the text layer already has the words; the loss is when the encoding carries nothing useful, as here.
- **At 4105aac:** yes. **Scripts:** `p6_both.py` (type3-scan), `p1_silent.py` (t3-*).

### A2. A picture whose data cannot be decoded is reported as "read and contained no text"
- **Where:** lines 1030-1045 and 2103 (`if errors and _damaged_pictures(page)`); false note at 2338-2340.
- **Input:** a full-page scan plus typed stamp, where the image is (a) a JPEG with a bad header, (b) a CCITT stream of zeros, (c) garbage Flate data, (d) an unknown filter, or (e) a JPEG with corrupted body bytes.
- **Expected:** `M_IMAGE_DAMAGED`. **Actual on a reading run (and on the quick pass for a full-page scan):** NATIVE, FULL, no page note, and the document note "1 page(s) carried image content that was read and contained no text". That sentence is false. No evidence marker, so accounting and retry see nothing.
- **Cause:** the damage check runs only when the geometry pass reports an error. That pass places images without decoding them, so only pictures that fail at load (zero width, bad JPX) are caught. Decode failure happens later, in `get_pixmap`, which carries on with a blank area.
- **The same loss with no note at all,** because `_damaged_pictures` asks only `page.get_images()`, or the page is never checked:
  - a damaged picture in an annotation appearance, in a tiling pattern, or inline (`p2_silent.py`: annot-damaged, pattern-damaged, inline-damaged): NATIVE, no notes;
  - a damaged full-page scan on a page with under 40 typed characters (line 2091 skips the check): kind OCR, text only "CONFIDENTIAL ABC 000123", no notes (`p6_both.py`, shortstamp-damaged);
  - a picture whose object is missing from the file (`p1_silent.py`, missing-object): no notes. A-24's "Known limits" covers a name the resources do not define; here the name is defined and the object is absent.
- A-24 says "A damaged picture that MuPDF cannot load is marked `M_IMAGE_DAMAGED` on every setting". That is true only for the load-time cases listed in the page's own resources. The disclosed "cut short" limit does not cover (a) to (d).
- **At 4105aac:** (a), (b) and the short-stamp case run there with the same result. The others were not run there.

### A3. When pypdf and MuPDF count pages differently, words and Bates numbers land on the wrong page
- **Where:** page indices from pypdf (line 2043) are used directly as MuPDF indices at 2101, 844-853 and 1317-1325. Only "MuPDF has fewer pages" is handled.
- **Input:** a page tree whose `/Kids` begins with a reference to a missing object (`99 0 R`). pypdf skips it; MuPDF counts it.
- **Actual, typed pages:** page 2's scanned notice is missing from page 2 with no page note, and its words appear in **page 3's** record, including page 2's stamp "ABC 000002". D-49 still protects page 3's locator.
- **Actual, three scans without a text layer:** page 2 is given letter 1 and `MNFV 000391`; page 3 is given letter 2 and `MNFV 000392`; **letter 3 is in no page**. Status FULL. The only hint is "1 page(s) routed to OCR recovered no text". Without the null entry the same three scans read correctly.
- **Expected:** compare the two page counts and mark the document when they differ. Here pypdf has 3 and MuPDF has 4, so the check is cheap.
- **At 4105aac:** yes for the typed-page case (run). The whole-page route used for scans is not changed by this commit (reasoned). **Scripts:** `p6_both.py` (null-kid), `p12_shift.py`.

## B findings

### B1. A small logo on a large sheet now costs a full-page rendering, 16 pages at a time (new in this commit)
- **Where:** `_ocr_pdf_regions`, lines 1315-1328: every page's 200-dpi array is held for a chunk of 16.
- **Input:** 48 x 36 inch sheets with typed text and one 200 x 80 pt logo, reading run, OCR stubbed out.
- **Actual, 6 pages:** peak memory 1,777 MB at 9206103 against 76 MB at 4105aac, where a picture under 25% was never rendered. That is about 285 MB a page, so roughly 4.6 GB for a full chunk of 16, and the walker runs up to 16 documents at once. The last two figures are extrapolated, not run.
- D-77 accepts unmeasured OCR *time*; memory is not mentioned anywhere. Fewer pages per chunk, or a limit by pixels, would bound it. **Script:** `p8_mem.py`.

### B2. A dead OCR engine that returns nothing raises no alarm on a production of mixed pages
- **Where:** `ocr_yield`, lines 607-622; `region_blank`, 2271-2278.
- **Input:** three PDFs of typed text plus a notice picture, reading run, `ocr_lines` returning `[]` (the case `ocr_available`'s docstring describes: an engine that "produces nothing on every page").
- **Expected:** `OCR_DEAD_ENGINE`. **Actual:** `ocr_yield` = (0, 0), no alarm, all documents FULL, each noted as "read and contained no text". The same engine on scans with no text layer does alarm. If the engine *raises*, the alarm works.
- A page read whole that comes back blank is uncounted for the same reason (reasoned).
- **At 4105aac:** yes. **Scripts:** `p11_walk.py` (through `walker.run`), `p4_misc.py dead`, `p6_both.py`.

### B3. MuPDF giving up on a page's content is known and ignored
- **Where:** line 2103; `errors` is dropped when no listed picture is damaged.
- **Input:** typed stamp, then 150 unknown operators, then a full-page scan. MuPDF stops interpreting the page before the picture.
- **Expected:** unmeasured, or some note. **Actual:** NATIVE, FULL, no note, both settings. A corrupt second content stream also gives no note; there I cannot say what it held.
- The code comment and a test say "an error elsewhere in the page says nothing about its pictures". That is wrong when the error ends the interpretation. I rated it B because the input is rare and MuPDF itself does not display the picture; I did not check other viewers.
- **At 4105aac:** yes for the operator case (run). **Scripts:** `p6_both.py`, `p2_silent.py`.

### B4. A page can be marked as missing evidence for a picture it never draws
- **Where:** lines 1040 and 2103-2104.
- **Input:** a page whose resources list a damaged image that the page does not draw (resource dictionaries are often shared between pages), plus one unknown operator.
- **Expected:** no marker. **Actual:** `M_IMAGE_DAMAGED` on the page and the document, both settings.
- **At 4105aac:** no, the marker is new. **Script:** `p2_silent.py` (listed-not-drawn+typo).

### B5. The region cap changes the extracted text but not the run identity
- **Where:** line 336 (`DOCIQ_MIXED_MAX_REGIONS`) and `effective_caps`, 381-387; `walker.effective_limits`.
- **Actual:** changing the cap from 24 to 0 changed the page's text and notes, while `effective_limits` compared equal. `effective_caps` exists so that a cap that changes evidence cannot hide under one identity (Codex B-2), and this cap is not in it. I set the module constant rather than the environment variable.
- **At 4105aac:** the omission is there too, by reading. **Script:** `p11_walk.py`.

## C findings

- **C1. Contradictory notes.** A page read whole carries both "the image regions were read separately" (lines 2319-2323) and "read whole because its pictures could not all be read separately". Run: `p4_misc.py whole`.
- **C2. A whole reading can replace a better region reading.** Lines 1377-1381 drop what the regions gave whenever the whole reading returns any text. With one region forced to raise and a stubbed poor whole reading, "SECOND PICTURE WORDS" was replaced by "SMUDGE", while the note says the whole page was read instead. The page does carry the transient marker. With real OCR and 2.5 pt type, 24 pictures (read by region) gave 24 of 24 "CRACK WIDTH nn MILLIMETRES" lines and 25 pictures (read whole) gave 4 of 25, mostly misspelled "WDTH". At 3 pt and above I saw no such loss. So "costs reading time and never evidence" is not strictly true. Run: `p4_misc.py replace`, `p7_fallback.py`.
- **C3. No test holds pictures in form fields.** Deleting the `fz_run_page_widgets` line left every picture-related test in `test_extract.py` passing. The behavior itself works today (`p5_geom.py`, widget). Run: `mut.py widgets-dropped`.
- **C4. The quick pass marks invisible pictures as unread evidence.** A picture clipped away entirely, or fully covered by a white box, gives `M_IMAGE_SKIPPED`. Over-disclosure, in the safe direction. Run: `p5_geom.py`.
- **C5. Stale wording.** `gui/pipeline.py` lines 86-87 still say a scan's image content "covers 90% or more"; the drawn areas *add up to* 90%, which is the wording an earlier round corrected elsewhere. The A-24 limits list omits pictures on a layer that is off by default and in hidden fields; both are left out with no note (`p5_geom.py`, layer-off, widget-hidden).

Outside the question asked: typed words in a FreeText annotation beside a text layer, with no picture on the page, are lost with no note (`p5_geom.py`). They are not a picture.

## Round 4's seven findings

| # | Finding | Result | Evidence |
|---|---|---|---|
| 1 | Cap and floor drops reported as OCR failures, no page named, false alarm | **Fixed** | 27 and 25 pictures: read whole, page named, no evidence marker. A 2 x 2 pt picture alone: no failure, no alarm. |
| 2 | Touching bands lose lines cut by an edge | **Fixed** | `test_a_scan_stored_as_touching_bands...` passes and failed under my read-twice mutant. |
| 3 | A failed region filed as permanent, never retried | **Fixed** | Through `walker.run`, with the first OCR call raising: the document was read again and the record is FULL, no notes, notice read once. |
| 4 | Repeat note fires on a caption below a chart, and per page | **Fixed** | Caption moved across the picture's edge in 7 steps: no repeated word went unnamed. The note now uses only regions that returned text. |
| 5 | Stencil filled with a shading or tiling pattern unseen | **Fixed** | Shading held by a test; I also ran colored and uncolored tiling fills, each read once. No committed test covers a tiling fill. |
| 6 | Exact counts loosened, read-twice mutant passes | **Fixed** | My read-twice mutant fails 9 tests. |
| 7 | Four new behaviors no test holds | **Fixed, by reading** | Tests exist for the cap, the retry, unmeasured pages and soft masks (dropping soft masks from `shown` fails a test). The register does not list round 4's four by name, so I could not match them one by one. |

## What held up

- Read exactly once: page rotation 180, CropBox, negative page origin, UserUnit 2 and 0.5, upside-down and 20-degree skewed pictures, white on black, faint gray, four blend modes, 30% opacity, transparency group, layer on, partial clip, patterns (single, nested, as a stroke), a soft mask holding the words, an inline image in a form, a picture in an annotation or form field.
- At 90 and 270 degrees the words are read once but in scrambled order, with a few letters lost at the start or end of a line.
- A scan shrunk to 1.8% of the page (2.2 pt type) was still largely read.
- Bates: no locator came from picture text on a MIXED page. A3's wrong locators come from page misalignment, not from this route.
- Threads: 816 extractions on 8 threads (OCR stubbed by a hash) matched the serial answer every time. One repeat run with real OCR was identical.
- **No access violation or other process crash occurred** in any run.
- Wrong `/Count` values in the page tree, and pages MuPDF does not have, are handled or marked.

## Not covered

- The full test suite (as instructed). My picture-related subset of `test_extract.py` passed at 9206103.
- Mutants for the cap boundary, crop rounding, partial text kept when the whole reading fails or is blank, soft-masked patterns, the damaged-picture exclusion in `ocr_yield`, and the document-level read-whole note: written in `mut.py`, no results obtained.
- OCR time and memory for a whole reading of a large sheet: `p13_big.py` is written but did not run.
- Real matter files, encrypted PDFs, XFA forms, PDF portfolios, the packaged build, and the GUI beyond its text.
- How often A1, A2 or A3 occurs in real productions.

The shell hook failed with "Permission denied" for long stretches. I retried and did not work around it; that is why the last two script items above are open.
