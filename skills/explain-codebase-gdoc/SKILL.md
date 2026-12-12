---
name: explain-codebase-gdoc
description: >-
  Produces a rich, well-formatted Google Doc guide explaining how one or more
  code repositories work, covering domain background, core architecture and
  mental model with toy-data examples and diagrams, a structured codebase
  walkthrough, cross-repo interactions, and a self-test quiz with a separate
  answer key. Use when the user asks for a deep explanation, onboarding guide,
  or architecture walkthrough of one or more repositories as a Google Doc. Not
  for explaining a single diff/PR or answering a quick one-off question.
---

# Explain Codebase (Google Doc)

Create a rich, clearly formatted Google Doc explaining one or more code repositories.

These instructions are harness-agnostic. Use whatever capabilities the current agent has to read files, search the repo, run commands, and create or edit a Google Doc. Do not assume a named product, plugin, connector, or document-API method. If a capability is missing, use the closest available method and say what was skipped.

## Step 1: Scope, destination, and explore

Unlike a diff, one or more repositories can be large. Confirm scope and build an accurate mental model before creating the doc:

1. **Confirm scope and destination.**
   - Identify every target repository (name and path) and whether the user wants a full-system guide or a focus on specific subsystems/flows. If the codebase is very large and no focus was given, either ask one brief scoping question or state which core subsystems/vertical slices you will cover in depth.
   - Check the Google Drive destination. If more than one Google account is available and the user did not specify an account or Drive folder, confirm the destination or use the default account and say which one you used.
2. **Map each repository.** Read manifests/build configs, `README`s/architecture docs, directory layout, entry points, core domain models, configuration, and representative tests.
3. **Map cross-repo seams (for multiple repositories).** Explicitly identify:
   - What each repository owns (source of truth for data, business logic, UI, infra).
   - How repositories interact (HTTP/gRPC APIs, events/queues, shared databases, shared packages/SDKs, build/deploy pipelines) and which repo is producer vs. consumer.
   - Where shared contracts, schemas, or client/server boundaries live in code.
4. **Stay grounded in real code.** Read the actual source files before describing behavior. Cite real file paths and symbol names (qualified with the repo name in multi-repo guides, e.g., `api-service: src/orders/submit.ts`). Never guess implementation details from filenames alone; if something is inferred or external, say so explicitly.

## Step 2: Required sections

Structure the document as one cohesive narrative using native Google Doc headings (title, then major sections, then subsections) so Google Docs' native **Document Outline** acts as an automatic table of contents:

- **Overview & System Map:** Plain-language summary of what the software does and why it exists. For multi-repo guides, open with a visual system map and a concise table listing every repository, its one-sentence responsibility, and its key interfaces.
- **Background:** Explain the problem domain and foundational concepts needed to understand the system, organized in two layers:
  1. *Deep background for beginners* (explicitly marked in a callout as skippable if already familiar) covering the domain concepts, protocols, or architectural patterns the codebase builds on.
  2. *Focused context* directly relevant to these repositories: key constraints, operational environment, and design goals.
- **Intuition & Architecture:** Explain the core mental model, the essence rather than every edge case.
  - Introduce the central abstractions, data models, and system/repo boundaries.
  - Trace 1-3 **concrete end-to-end scenarios using toy data** (e.g., a realistic request, event, or user action), showing concrete example payloads and state transitions as data moves across components and repository boundaries.
  - Use diagrams liberally to make structure and flow immediately visible.
- **Codebase Walkthrough:** A curated, conceptual tour of the code grouped in a logical order (by subsystem, lifecycle, or vertical slice, never a raw directory dump).
  - Cover entry points, core modules, key data structures/interfaces, and (for multi-repo) the exact boundary/contract files where repositories meet.
  - Show short, well-annotated code excerpts with real file paths rather than large unbroken dumps.
  - Include a concise **Where to Look** guide: a table mapping common change scenarios to files/repos, non-obvious invariants or conventions, and how to build, run, and test locally.
- **Self-Test Quiz & Answer Key:** Write 5-7 medium-difficulty multiple-choice questions (5 for a single repo; up to 7 for multi-repo systems) that test genuine understanding of the mental model: tracing a scenario, identifying ownership/boundaries, or predicting the impact of a change. Avoid trivial syntax questions.
  - Because Google Docs has no interactive click-to-reveal blocks, **separate questions from answers** so the reader isn't spoiled:
    - Put the numbered questions (with options A-D) in the main **Quiz** section.
    - Put the **Quiz Answer Key** in a separate Google Doc tab titled `Quiz Answer Key`, or, if tabs are unavailable, after a clear page break at the end of the doc.
    - For every question in the Answer Key, explain *every* option with a correct/incorrect mark so the reader understands why the right answer works and why each distractor is wrong.

## Step 3: Writing style, diagrams, and Google Docs formatting

- **Prose style:** Write with the clarity, precision, and narrative flow of Martin Kleppmann: engaging, classic prose that explains *why* things are designed the way they are, with smooth transitions between sections.
- **Reusable diagram families:** Pick 2-3 clean diagram styles and reuse them consistently throughout the guide so the reader learns one visual language:
  - *System / repo topology & data-flow diagrams* showing components, repo boundaries, protocols, and **concrete example data** on the connections.
  - *Sequence / lifecycle diagrams* stepping through a toy scenario across modules or repos.
  - *Simplified UI, state, or schema diagrams* illustrating what users see or how core records transform.
- **No ASCII diagrams. Render real images or native tables.** Google Docs HTML import often strips SVG, Flexbox, and CSS Grid, so do not rely on raw SVG or CSS-positioned box diagrams in the imported HTML. Instead:
  - **Preferred for flow/topology/sequence diagrams:** Render crisp high-DPI PNG images locally in `/tmp/` (using Mermaid CLI `mmdc`, Graphviz `dot`, Python/Pillow/matplotlib, or headless browser SVG-to-PNG) and insert them into the doc, sized cleanly to page width (for example about 468 pt for wide diagrams).
  - **Great for tabular flows, repo maps, and schemas:** Use native tables (for example *Step | Repo / Component | Input / Example Payload | Output / Side Effect*) and polish borders and shading after insert.
- **Callouts:** Represent callouts as styled single-cell tables with soft background fills and a colored left border (for example `#E8F0FE` blue for key concepts/definitions, `#FEF7E0` amber for invariants/edge cases/tradeoffs, `#F1F3F4` gray for "Skip if familiar" notes).
- **Code blocks:** Place code excerpts in single-cell tables with a light neutral fill (`#F8F9FA`), subtle border, monospace font (`Roboto Mono` or `Courier New`, `9pt`), and preserved line breaks and indentation.

## Step 4: Publish and verify

1. **Create the Google Doc:**
   - Prefer creating the doc from structured HTML so headings, bold/italic text, bulleted/numbered lists, callout boxes, code tables, and data tables become native Google Doc elements in one step. If HTML import is unavailable, create the doc and apply the same structure with the document tools the harness provides.
   - Name the document with today's date prefix for clean Drive sorting, e.g.: `YYYY-MM-DD <System / Repo Name> Codebase Guide`.
2. **Insert diagrams and polish:**
   - Read the created document back before inserting images or restyling tables. Do not guess character or table positions.
   - Replace diagram placeholders with the rendered PNGs, polish key tables/callouts, and create the `Quiz Answer Key` tab when tabs are available.
3. **Post-creation verification:** Read the created doc back and verify:
   - Native heading hierarchy is intact (so Google Docs Document Outline works cleanly).
   - Code blocks preserved newlines and indentation (nothing collapsed onto one line).
   - No ASCII-art diagrams or leftover diagram placeholder text remain.
   - Every diagram image inserted cleanly, and the Quiz Answer Key is separated from the Quiz questions with per-option correct/incorrect explanations.
   - All cited repo names, file paths, and symbols were verified directly against the codebase.
4. **Report back:** Return the clickable Google Doc URL (`https://docs.google.com/document/d/<documentId>/edit`), the Google account/folder where it was saved, and a brief summary of the repositories and subsystems covered.
