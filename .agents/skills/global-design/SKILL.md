---
name: global-design
description: "Apply universal design rules to interfaces across projects, independent of each project's brand or design system."
---

# Global Design

Apply these rules to interface work in every project. Follow the project's own brand, tokens, and component system alongside these universal requirements.

## Icons

Use icons from a compatible icon library, preferring one already used by the project. Do not hand-author SVG icons or draw icon shapes with CSS. If no icon library is available, use clear text labels or an icon library suitable for the project. Create an SVG manually only when the user explicitly asks for it.

## Form fields

Style every text-entry, search and selection field to match the site's Design System, including typography, colors, borders, icons where useful, focus and disabled states. Use custom dropdowns for option lists and suggestions; style the closed control, options, scrolling, focus, selection and disabled states with the site's tokens instead of browser-native appearance. Preserve keyboard navigation, accessibility and correct form values. Reuse shared components across pages rather than creating isolated field styles.

Use helpful placeholders to show an example or expected format, but keep a persistent visible label so the placeholder is never the field's only name. For strategically important fields, guide and validate known formats in the frontend before submission; for example, reject an invalid email address that lacks `@` and show a clear inline correction message. Avoid format rules that reject otherwise valid user input.

When any text-entry or selection field receives focus, highlight the field by changing its own border to the Design System's focus-color token. Apply the same treatment for pointer and keyboard focus across all fields. Do not add an outline, external shadow or second contour.

Text areas should grow automatically to fit their entered content. Disable manual drag resizing and keep internal scrolling off while the field is expanding.

## Icon balance and content clarity

Use a modest number of meaningful library icons to aid scanning and recognize actions; important calls to action should usually pair a relevant icon with a clear text label. Avoid both icon-free screens when icons would clarify the interface and decorative overuse. Do not repeat the same message in nearby components; give each heading, field, card and status a distinct purpose.

## Images

Choose an optimized image format and compression level that reduce payload size without visibly damaging important detail. WebP is a good default for photographic images when supported by the project's delivery stack. Avoid excessive compression or unnecessary upscaling.

## Important calls to action

Give important calls to action a subtle hover animation, usually a light color change. Keep it brief and avoid layout shifts; provide a clear `:focus-visible` state for keyboard users and respect reduced-motion preferences.

## Similarity and alignment in repeated content

When cards or other repeated components show the same fields, align corresponding rows only among items that share the same visual row, especially in wide desktop layouts. If one card's value wraps, let matching rows in cards beside it on that row share the required height so their following content stays level. Size each visual row independently; do not carry extra height from one row into the next. Use shared grid tracks rather than fixed heights that clip content. At narrow breakpoints, apply the rule to the items that share each row there and let stacked content flow naturally.
