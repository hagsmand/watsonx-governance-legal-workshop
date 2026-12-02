# OpenPages for Beginners: 3-hour click-and-look workshop

Beginner workshop guide for people who are new to IBM OpenPages (the IBM watsonx Governance console, OpenPages 9.2.1.1 in the lab). Participants only open screens and read them. Nobody creates, edits, approves or deletes anything.

- `index.html` is the finished guide. One self-contained file: open it in any browser, no server needed.
- 6 hands-on parts plus a wrap-up. 49 numbered clicks, 40 screenshots, and a 5-question quiz after every part (35 questions).
- Screenshot markers: **red number** = click (numbers restart in each part), **green letter** = look only, **black cross** = do not click.
- The facilitator page at the bottom of the guide has the pre-flight checklist, the answer key and the list of what was created in the lab.

## Layout

The guide is paged: one page at a time (15 pages: welcome, how to follow, agenda, safety, Parts 1 to 7, help, glossary, quiz score, facilitator). A contents list (a drawer on narrow windows), a route bar with the 7 parts, and Previous / Next buttons move between pages. Links such as `index.html#part5` or `#fig-p5-3-risk` open the right page. Inside Parts 1 to 6 each step list sits next to or above its picture, steps can be ticked off (not saved), and printing shows every page in order.

The redesign changed layout and style only. `tools/check_content.py` proves it: it compares all visible text, picture alt text, picture bytes, quiz answers and explanations, and element ids between two builds.

```bash
python3 -I tools/check_content.py path/to/old-index.html index.html
```

## Rebuild

`index.html` is generated. Edit the files in `src/`, then run:

```bash
python3 build.py
```

| File | What it holds |
| --- | --- |
| `src/workshop.html` | The text. Custom tags `<fig>`, `<k>`, `<steps>`, `<s>` and `{{quiz N}}`. |
| `src/quizzes.json` | The 35 quiz questions, answers and explanations. |
| `src/style.css`, `src/app.js` | Look, page routing, quiz script. |
| `src/fonts/` | Atkinson Hyperlegible Next (SIL Open Font License), embedded in the page. |
| `tools/check_content.py` | Checks that a redesign left the content unchanged. |
| `images/*.webp` | One screenshot per figure, markers already drawn on it. |
| `images/markers.json` | Which markers each screenshot carries. |

The build stops with an error if the red numbers on the pictures do not match the numbered steps, if a picture is missing, if a quiz does not have 5 questions, or if a link points nowhere.

## Taking new screenshots

The capture and marker toolkit is not part of the guide. Copies are in `.workshop-build/` (git-ignored: the raw captures show the whole lab console, including other people's records). It drives only the Firefox window with the console open, and it needs macOS Screen Recording and Accessibility permission. Figure specs are in `.workshop-build/bin/figs.py`.

## Status and limits

- Every screenshot comes from one lab console, signed in as an administrator (`cpadmin`). The guide has **not** been tested with a normal participant account. See section 3 of the facilitator page.
- The sign-in page is not shown, because capturing it needs credentials.
- One sample record was created for the workshop: the use case `WS-DEMO Contract Review Assistant`. The facilitator page lists it.
- The earlier guide (watsonx.governance and OpenScale) is kept in `legacy/index-v1.html`.
