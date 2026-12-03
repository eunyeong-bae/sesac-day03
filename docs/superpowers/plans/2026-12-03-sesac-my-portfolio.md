# sesac_my_portfolio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and publish a minimal Korean frontend developer portfolio as a public HTML/CSS GitHub repository and a Vercel production site.

**Architecture:** Keep the app as a clean, independent repository directory named `sesac_my_portfolio`, with a semantic root `index.html`, one stylesheet, and the supplied resume PDF under `assets/`. Connect that repository to a Vercel project configured for static deployment from the repository root.

**Tech Stack:** HTML5, CSS3, Git/GitHub, Vercel static deployment.

**Spec:** `docs/superpowers/specs/2026-12-03-sesac-my-portfolio-design.md`

## Global Constraints

- Repository name: `sesac_my_portfolio`; visibility: public.
- Use plain HTML and CSS; do not add JavaScript or a framework.
- Include all seven projects, career history, skill groups, AI Innovator education, certificates/language, and a working resume download.
- Keep the site minimal, responsive, image-free, and in Korean.
- Publish only the portfolio files and the requested resume PDF; do not push coursework or existing `sesac-day03` history.
- Do not add contact details to the page beyond what is already present in the downloadable resume.

## Review Focus

- Narrow mobile viewport: navigation, skills, and project summaries stay readable and do not overflow.
- Public resume URL: the download points to the committed PDF and retains its Korean filename.
- Missing project URLs: no inactive or misleading project action links appear.
- Course dates: the current course is identified as in progress through 2027.02.03.
- Vercel source: project is linked to the new public GitHub repository and serves the root `index.html`.

---

### Task 1: Build the static portfolio

**Files:**
- Create: `sesac_my_portfolio/index.html`
- Create: `sesac_my_portfolio/styles.css`
- Create: `sesac_my_portfolio/assets/이력서_배은영.pdf`

**Interfaces:**
- `index.html` loads `styles.css` and links to `assets/이력서_배은영.pdf` using the `download` attribute.

- [ ] Create the new standalone app directory without changing the existing `sesac-day03` Git history.
- [ ] Add the semantic one-page content and all verified details from the design spec; leave course outcomes in progress and omit unsupplied profile/project URLs.
- [ ] Add responsive styles for desktop and narrow mobile screens, with accessible focus states and reduced-motion-safe behavior.
- [ ] Copy the supplied resume PDF into the assets path, preserving a Korean download filename.
- [ ] Inspect the rendered page at desktop and mobile widths and confirm the resume link resolves to the local PDF.

### Task 2: Create and publish the public GitHub repository

**Files:**
- Create: Git repository rooted at `sesac_my_portfolio/`

**Interfaces:**
- Production branch: `main`; remote: `https://github.com/<owner>/sesac_my_portfolio.git`.

- [ ] Confirm the target repository name is not already present in the authenticated Git namespace; if it exists, inspect it and reuse only if it is the user's intended empty portfolio repository.
- [ ] Initialize a clean Git repository in the app directory, commit only the three portfolio deliverables, and create the public `sesac_my_portfolio` GitHub repository.
- [ ] Push `main` and confirm the remote contains only the portfolio site and requested resume asset.

### Task 3: Connect and deploy with Vercel

**Files:**
- Create/configure: Vercel project linked to the GitHub repository.

**Interfaces:**
- Production source: `main` branch of `sesac_my_portfolio`; output: Vercel-generated production URL.

- [ ] Create or reuse the Vercel project linked to the repository, with root directory `.` and no build command or framework preset required for root static HTML.
- [ ] Deploy the connected repository to production.
- [ ] Confirm deployment status is ready and fetch the deployed homepage and resume PDF successfully.
- [ ] Report the GitHub repository URL and production URL.
