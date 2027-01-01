# Check the one-pager

**Takeaway:** Validate the static files without replacing the delivered image.
The smoke test checks the consistency of Markdown, HTML and PNG and the layout
of the HTML, using the existing validator.

## Check the committed PNG

The portrait profile requires exactly 1200 × 1800 pixels. CI reads the delivered
PNG dimensions, not a newly rendered deliverable. A size mismatch fails validation.

## Match the required phrases

Every phrase in the HTML content manifest must appear in both this Markdown and
the visible HTML. The validator reports which phrase is missing and from which
format. It does not perform OCR on the PNG; visual inspection remains a separate step.

## Run Chrome for DOM checks

Headless Chrome inspects the HTML canvas, overflow and typography diagnostics.
It creates a temporary QA screenshot, not a replacement for the delivered image.
Incorrect canvas dimensions or overflowing boxes fail validation.

**Source:** [One-pager validator](../scripts/validate_onepager.py) and
[Quality gates](../references/quality-gates.md). This is a synthetic CI smoke-test
fixture, not a summary of an external article.
