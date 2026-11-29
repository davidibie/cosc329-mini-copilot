# Mini Copilot presentation

The [Canvas presentation assignment](https://canvas.ubc.ca/courses/196114/assignments/2503379) is due December 2, 2026 at 2 p.m. Pacific. Submit a publicly viewable video URL. The assignment page specifies no runtime. The following outline targets about two minutes.

## Set up the recording

Use the [selected editor configuration](EDITOR_COMPARISON.md#choose-and-record-the-setup). Enlarge the editor text or use screen magnification so the source and suggestion buttons are readable. Have the results slide and a blank editor ready.

## Recording script

| Time | On screen | Say |
| --- | --- | --- |
| 0:00–0:20 | Project title and both names | “We built Mini Copilot, a Python editor that suggests up to five words as you type. We wanted to see whether using the structure of unfinished code could improve those suggestions.” |
| 0:20–0:40 | Results slide | “We trained on Python libraries, chose the word 10-gram in five-fold validation, and added a syntax-based reranker. On six separate test projects, the correct word appeared in the first five suggestions 27.15% of the time with the hybrid and 25.24% with the word model.” |
| 0:40–1:20 | Editor and model selector | “Here I’m trying to append a value to this list. I type `items = []` and then `items.ap` on the next line. The word 10-gram leaves `append` out of the first five. Switching to Hybrid moves it into second place. I can select it and finish the call with `(3)`.” |
| 1:20–1:40 | Mid-word import, if time permits | “When I accept `Path` with my cursor after `Pa` in `PathBuilder`, the editor replaces the whole identifier. It also clears suggestions inside comments.” |
| 1:40–2:00 | Results slide or editor | “Both modes are working. The hybrid helps when the syntax predictor agrees with a word already in the candidate pool. In the list example, `app` still ranks first. The improvement is small overall, and the word model had slightly lower edit distance.” |

## Results slide

**Does Python syntax improve Mini Copilot’s suggestions?**  
32,937 whole-word targets from six held-out Python projects

| Model | Correct first | Correct in first five | Mean edits |
| --- | ---: | ---: | ---: |
| Word 10-gram | 14.59% | 25.24% | **5.68** |
| AST | 5.26% | 13.53% | 7.19 |
| Hybrid | **15.05%** | **27.15%** | 5.71 |

**Takeaway:** Syntax reranking improved top-five accuracy by 1.91 percentage points. It can only promote words in the n-gram’s candidate pool.

Before uploading, play the recording through once and open its share link in a signed-out browser to check that classmates and graders can view it.
