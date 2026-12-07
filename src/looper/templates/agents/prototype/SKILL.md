---
name: prototype
description: Create navigable frontend prototypes with dynamic example data centralized in one JSON file and accessed through a logical get_mock_fake function.
---

# Prototype

Use this skill when the user asks for a clickable, navigable prototype or asks to explore a feature through a working UI. Implement the frontend directly; this workflow does not use Looper backlog or implementation loops.

## Workflow

1. Inspect the existing app, its routes, components, and visual system. When `.looper/design.html` exists, follow its tokens and interaction patterns.
2. Build the requested screens, navigation, and interactions so the prototype can be explored through the UI.
3. Keep all dynamic example data in one project JSON mock file. Read its values only through a logically named `get_mock_fake` function (adapt casing to the language, such as `getMockFake`). Components must not import or read the JSON directly.
4. Treat API, database, session, configuration, search, event, calculated, and other externally sourced values as dynamic mock data. Keep fixed labels and visual copy in the UI.
5. Keep the mock data realistic and internally consistent. Reuse a known real contract when one is available; otherwise model only what the requested prototype needs and do not imply that a backend or integration exists.
6. Keep interactions local to the prototype. Do not add backend controllers, persistence, external API calls, backlog steps, or Looper implementation loops as part of this workflow.
7. Summarize the screens and interactions implemented, identify the single mock JSON and getter, and report any missing requirements that prevented part of the prototype.
