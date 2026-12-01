---
name: ui-ux-audit
description: UX and UI audit of a page, component, flow or screenshot — usability heuristics, accessibility (WCAG 2.2 AA), visual hierarchy, copy, mobile layout — with a prioritized fix list, and optionally applying the fixes. Use for "ux", "audit", "usability", "istifadəçi təcrübəsi", "kullanıcı deneyimi", "accessibility", "a11y", "user flow", "wireframe".
---

# UI/UX audit

## 1. Scope

Name the target (URL, file, component, screenshot) and the primary user task on it in one sentence.
If neither is given and the repo is a site, pick the most visited page (home or getting started).

## 2. Look at it for real

Render it — Playwright screenshot at 1440 px and 390 px wide (deviceScaleFactor 1, for yourself),
plus keyboard-only tab through the page. Do not audit from source alone.

## 3. Check

- **Task flow**: steps to complete the primary task; dead ends; what happens on error/empty state.
- **Nielsen heuristics**: status visibility, real-world language, control/undo, consistency, error prevention,
  recognition over recall, efficiency, minimal design, error recovery, help.
- **Accessibility (WCAG 2.2 AA)**: text contrast ≥ 4.5:1 (3:1 large), visible focus, labels on inputs,
  alt text, heading order, target size ≥ 24 px, `prefers-reduced-motion`, no keyboard traps.
- **Visual hierarchy**: one clear primary action per view, scan path, spacing rhythm, type scale.
- **Mobile**: no horizontal scroll, thumb-reachable primary actions, readable 16 px body.
- **Copy**: plain verbs, sentence case, buttons say what they do.

## 4. Report

A table: `Severity (High/Med/Low) | Where | Problem | Fix`. High = blocks the task or fails WCAG AA.
Lead with the top 3. Keep it to what you observed — no generic advice.

## 5. Fix (if asked or obviously wanted)

Apply High items first, using the `frontend-design` skill for any visual changes, then re-screenshot
and show before/after.
