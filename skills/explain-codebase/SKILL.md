---
name: explain-codebase
description: >-
  Produces a rich, interactive, self-contained HTML guide explaining how one or
  more code repositories work, covering domain background, core architecture
  and mental model with toy-data examples and diagrams, a structured codebase
  walkthrough, cross-repo interactions, and an interactive quiz. Use when the
  user asks for a deep explanation, onboarding guide, architecture walkthrough,
  or visual overview of a repository, codebase, or multi-repo system. Not for
  explaining a single diff/PR or answering a quick one-off question.
---

# Explain Codebase

Create a rich, interactive, self-contained HTML explanation of one or more code repositories.

These instructions are harness-agnostic. Use whatever capabilities the current agent has to read files, search the repo, run commands, and write the HTML file. Do not assume a named product, plugin, or connector.

## Step 1: Scope and explore before writing

Unlike a diff, a repository (or set of repositories) can be large. Build an accurate mental model before drafting:

1. **Confirm scope.** Identify every target repository (name and path) and whether the user wants a full-system guide or a focus on specific subsystems or flows. If the codebase is very large and no focus was given, either ask one brief scoping question or explicitly state which core subsystems/vertical slices you will cover in depth.
2. **Map each repository.** Read manifests/build configs, `README`s/architecture docs, directory layout, entry points, core domain models, configuration, and representative tests.
3. **Map cross-repo seams (for multiple repositories).** Explicitly identify:
   - What each repository owns (source of truth for data, business logic, UI, infra).
   - How repositories interact (HTTP/gRPC APIs, events/queues, shared databases, shared packages/SDKs, build/deploy pipelines) and which repo is producer vs. consumer.
   - Where shared contracts, schemas, or client/server boundaries live in code.
4. **Stay grounded in real code.** Read the actual source files before describing behavior. Cite real file paths and symbol names (qualified with the repo name in multi-repo guides, e.g., `api-service: src/orders/submit.ts`). Never guess implementation details from filenames alone; if something is inferred or external, say so explicitly.

## Step 2: Required sections

Structure the explanation as a single narrative with smooth transitions across these sections:

- **Overview & System Map:** Plain-language summary of what the software does and why it exists. For multi-repo guides, open with a visual map showing every repository, its one-sentence responsibility, and how they connect.
- **Background:** Explain the problem domain and foundational concepts needed to understand the system. Because the reader's background is unknown, organize this in two layers:
  1. *Deep background for beginners* (explicitly marked as skippable if already familiar) covering the domain concepts, protocols, or architectural patterns the codebase builds on.
  2. *Focused context* directly relevant to these repositories: key constraints, operational environment, and design goals.
- **Intuition & Architecture:** Explain the core mental model, the essence rather than every edge case.
  - Introduce the central abstractions, data models, and system/repo boundaries.
  - Trace 1-3 **concrete end-to-end scenarios using toy data** (e.g., a realistic request, event, or user action), showing concrete example payloads and state transitions as data moves across components and repository boundaries.
  - Use diagrams liberally to make structure and flow immediately visible.
- **Codebase Walkthrough:** A curated, conceptual tour of the code grouped in a logical order (by subsystem, lifecycle, or vertical slice, never a raw directory dump).
  - Cover entry points, core modules, key data structures/interfaces, and (for multi-repo) the exact boundary/contract files where repositories meet.
  - Show short, well-annotated code excerpts with real file paths rather than large unbroken dumps.
  - Include a concise **Where to Look** guide: where common types of changes belong, non-obvious invariants or conventions, and how to build, run, and test locally.
- **Interactive Quiz:** Write 5-7 medium-difficulty multiple-choice questions (5 for a single repo; up to 7 for multi-repo systems) that test genuine understanding of the mental model: tracing a scenario, identifying ownership/boundaries, or predicting the impact of a change. Avoid trivial syntax questions.
  - Present each question interactively: clicking an option immediately reveals whether it is correct or incorrect along with a specific explanation of *why* that option is right or wrong.
  - Include a lightweight score tracker and a reset option so the reader can test themselves cleanly.

## Step 3: Writing style and diagrams

- **Prose style:** Write with the clarity, precision, and narrative flow of Martin Kleppmann: engaging, classic prose that explains *why* things are designed the way they are, with smooth transitions between sections.
- **Reusable diagram families:** Pick 2-3 clean diagram styles and reuse them consistently throughout the guide so the reader learns one visual language:
  - *System / repo topology & data-flow diagrams* showing components, repo boundaries, protocols, and **concrete example data** on the connections.
  - *Sequence / lifecycle diagrams* stepping through a toy scenario across modules or repos.
  - *Simplified UI, state, or schema diagrams* illustrating what users see or how core records transform.
- **No ASCII diagrams.** Always build diagrams with clean HTML/CSS or inline SVG, and use semantic HTML lists and tables for structured data.
- **Callouts:** Use distinct callout boxes for key concepts and definitions, design tradeoffs ("Why this way?"), important edge cases/invariants, and "Skip if familiar" signposts.

## Step 4: Output format and verification

- **Single self-contained HTML file:** Inline all CSS and JavaScript (no external CDN dependencies required so it works reliably offline).
- **One long scrolling page:** Use clear section headers and a table of contents (linking to every section). Do **not** use tabs for top-level sections. Include clean responsive styling so it reads comfortably on both desktop and mobile.
- **Output location & filename:** Save the file outside the target code repositories in a global folder (e.g., `/tmp/` or a dedicated explanations directory), and always prefix the filename with today's date in `YYYY-MM-DD-` format so explanations stay time-sorted and out of version control. Example: `/tmp/2026-04-15-explanation-<slug>.html`.
- **Code block whitespace rule:** Always use `<pre><code>` for code blocks. If you use a custom-styled container instead, its CSS **must** include `white-space: pre` or `white-space: pre-wrap`, or the browser will collapse newlines into a single line.
- **Pre-save self-check:** Before replying to the user, verify the saved HTML file:
  1. Every code block uses `<pre>` or has `white-space: pre` / `white-space: pre-wrap` in CSS.
  2. There are no ASCII-art diagrams anywhere in the HTML.
  3. All table-of-contents anchor links match real section IDs, and the quiz JavaScript works with per-option feedback.
  4. All cited repo names, file paths, and symbols were verified directly against the codebase.
- **Report back:** Return the exact file path to the generated HTML guide along with a brief summary of the repositories and subsystems covered.
