# slidev-template

Slidev theme, templates and scripts for 3mdeb slides and A4 reports. A
presentation repository carries this repository as its `slidev-template`
submodule. [README.md](README.md) is the user guide.

## Layout

| Path                  | What it is                                                     |
| --------------------- | -------------------------------------------------------------- |
| `slides-template.md`  | headmatter that wraps a `format: slides` document, 16:9        |
| `report-template.md`  | headmatter that wraps a `format: report` document, A4 portrait |
| `theme/layouts/`      | the layouts, `report*.vue` for reports                         |
| `theme/styles/`       | `slides.css` for slides, `report.css` for report pages         |
| `global-top.vue`      | the footer with the copyright string                           |
| `components/`         | Vue components for documents, such as `Footnotes`              |
| `public/`             | images and fonts, served from `/`                              |
| `scripts/`            | the preview, export, test and report check scripts             |
| `tests/`              | Playwright smoke and visual regression tests, with baselines   |
| `slides.md`, `slides` | written by the scripts on each run, gitignored                 |

## Commands

From the presentation repository, the parent of this directory:

```sh
./slidev-template/scripts/render-slides.sh <document.md>      # live preview
./slidev-template/scripts/ci/gen_slides.sh <slides.metadata>  # export to PDF
./slidev-template/scripts/report-page-height.py <report.md>   # report page fill
```

From this directory:

```sh
./scripts/run-tests.sh          # all Playwright tests
./scripts/run-tests.sh update   # update the visual baselines
./scripts/run-tests.sh broken   # prove each test detects its regression
./scripts/run-tests.sh conf     # the .slidev.conf tests, shell only
```

The preview, the export and the Playwright tests run in Docker.

## Formats

The `format` key in a document's first frontmatter block selects
`<format>-template.md`. A document without the key is `slides`. The README
section "Document formats" has the details.

## Report page fill

`scripts/report-page-height.py` estimates how full each page of a report is. It
needs no browser and no Docker:

```sh
./slidev-template/scripts/report-page-height.py [-v] <report.md> [PAGE...]
```

- It works only for `format: report` for now. On any other format it stops with
  an error. Slides have no model yet.
- It needs Pillow, and reads the Montserrat fonts in `public/fonts/montserrat/`.
- `used [px]` is the height of the page's content. `left [px]` is the room
  before a full page, and `left [lines]` the same room in body lines. A negative
  value means the page overflows.
- `status` sums the page up, see the table below.
- `-v` lists each block of a page with its line count.
- Under a page it lists each code line wider than its block. Such a line scrolls
  in the browser.
- It models headings, paragraphs, lists, tables and code blocks. Images, HTML
  and Vue components are outside the model, so a page with one needs a look in
  the preview. It skips the cover and every page with frontmatter of its own.
- The constants at the top of the script mirror `theme/styles/report.css` and
  `report-template.md`. A change to the sizes, margins or fonts of the report
  layout needs the same change in the script, in the same commit.

| Status          | Meaning                                                  |
| --------------- | -------------------------------------------------------- |
| `over`          | the page overflows                                       |
| `check fit`     | the page is too close to the limit for the model to tell |
| `full`          | the page fits, with no room for another line             |
| `check +1 line` | the page fits, and one more line is too close to tell    |
| `room`          | the page fits, and so does at least one more line        |

A `check` page needs a look in the preview. The model is good to about 6 px.

Run it after every edit of a report page. The browser has the last word: a text
line that fills the width to within about 10 px can wrap there.

## Conventions

- Documents are Slidev Markdown. `mdformat` rewrites their `---` page
  separators, so wrap them by hand.
- Slidev parses each page on its own. A reference link needs its definition on
  the same page, and a page split moves the definitions with the text.
- In a `report` page, a `#` heading is the running header. `##` and lower
  headings structure the page body.
- A change that alters rendering updates the baselines in
  `tests/visual-regression.spec.ts-snapshots/` in the same commit.
- Commits carry a sign-off: `git commit -s`.
