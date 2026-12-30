# On Reading Clear Pages

The Puerta de Alcalá is a Madrid gate that carries an inscription: a structure you pass through with words on top. **mdreada** brings that same quiet clarity to long-form Markdown reading.

## The Five Openings

- **Vitela Paper Ground:** Warm `#F1E6CC` canvas eliminates harsh white glare during long sessions.
- **Editorial Measure:** Line length stays capped at `680 px` with generous vertical rhythm.
- **Rubricated Hierarchy:** Headings and active markers use Rúbrica `#A32D1C` for instant scanning.

> "A small mark, a clear page. Plain, patient and brief — every margin serves the text."

```bash
$ mdreada open ./docs/alcala-guide.md --theme vitela
$ mdreada export --format pdf --measure 680px
# Ready in 14 ms · 1,420 words indexed
```

> [!GLOSS]
> Like Spanish monastery glosses written beside the main text, mdreada keeps backlinks and outlines in quiet side rails without crowding the reading column.

## Typography & Measure

| Role | Typeface | Size / Weight | Color |
| :--- | :--- | :--- | :--- |
| Document H1 | Ibarra Real Nova / Georgia | 34 px / Bold | `#2B2118` |
| Section H2 | Ibarra Real Nova / Georgia | 22 px / Bold | `#A32D1C` |
| Body Prose | Source Sans 3 / Segoe UI | 15 px / Regular | `#2B2118` |
| Code & Meta | Consolas | 13 px / Regular | `#D9A93F` |

## Pre-Flight Checklist

- [x] Verify Vitela `#F1E6CC` ground
- [x] Cap reading measure at 680 px
- [ ] Test 32 px minimum mark size
