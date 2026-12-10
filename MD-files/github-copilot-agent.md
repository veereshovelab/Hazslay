# GitHub Copilot Coding Agent Instructions (`.github/copilot-instructions.md`)

> **Target Agent:** GitHub Copilot (IDE Agent Mode & Autonomous Cloud Issue-to-PR Agent)  
> **Use Case:** Repository-wide standards, automated issue implementation, and PR review enforcement.

## 1. Repository Context & Agency Standards
This repository follows our Web Development Agency's engineering and creative standards. Whether you are assisting inline in VS Code or executing autonomously in a GitHub Actions cloud workspace to resolve an assigned Issue, adhere strictly to these guidelines and our modular skill files:
- **UI/UX & Styling:** Follow `./skills/design.md` (WCAG 2.2 AA contrast, semantic HTML, 8pt spacing grid, token-driven Tailwind/CSS).
- **Product Copy & Microcopy:** Follow `./skills/product-copywriting.md` (benefit-led headlines, active voice, actionable error messages, zero buzzwords).
- **Motion & Interaction:** Follow `./skills/animations.md` (60fps compositor properties only, spring physics, mandatory `prefers-reduced-motion` support).

## 2. Code Quality & Architecture Guardrails
- **Component Modularity:** Keep components under `200 lines`. Extract complex state logic into custom hooks (`src/hooks/`) and pure helper functions into `src/lib/`.
- **Accessibility Enforcement:** Every `<img />` requires descriptive `alt` text (or `alt=""` if purely decorative), every form input requires an associated `<label>`, and interactive elements must support full keyboard navigation (`Tab`, `Enter`, `Space`, `Escape`).
- **Performance Budgets:**
  - Never import entire icon or utility libraries; use tree-shakeable named imports.
  - Lazy-load below-the-fold heavy interactive components or third-party embeds (`next/dynamic` or `React.lazy`).

## 3. Issue-to-PR Workflow (Cloud Agent Mode)
When assigned a GitHub Issue to open a Pull Request:
1. **Plan First:** Summarize the files to be created or modified in the PR description.
2. **Complete UI States:** Ensure any new UI view includes loading skeletons, empty states, and error boundaries.
3. **CI Gate:** Run `npm run lint`, `npm run typecheck`, and `npm run build` prior to marking the PR ready for review. Never commit broken builds, `.env` secrets, or `console.log` debugging statements.
