# sesac_my_portfolio Design

## Intent

Create a Korean, one-page portfolio website for 배은영 to share with recruiters and headhunters while applying for frontend developer roles. The page should make professional experience, projects, technical skills, and education easy to scan, with a working resume download. The repository must be a clean project containing only this website and its required assets, separate from the existing `sesac-day03` coursework repository.

## Goals

- Introduce 배은영 as a frontend engineer with 4 years 5 months of experience in web and mobile services.
- Present the user's practical frontend skills and career history.
- Include all seven projects from the supplied portfolio PDF, including the legacy groupware app migration to React Native.
- Include the current AI Innovator training program and its dates and curriculum summary.
- Provide a working download link to the supplied resume PDF.
- Use a restrained, minimal visual design without a hero image.
- Make the page work on desktop and mobile and deploy it to Vercel from the new GitHub repository `sesac_my_portfolio`.
- Create the GitHub repository with public visibility, as requested.

## Non-goals

- No backend, database, user accounts, or contact form.
- No project detail routes, GitHub/demo links, or external profile links until the user supplies real URLs.
- No image assets.
- No edits to the existing `sesac-day03` project or its Git history.
- No custom domain setup.

## Audience and success

Primary audience: company recruiters and headhunters screening a frontend developer candidate. A successful visit lets them quickly identify the candidate's role, experience, core tools, project breadth, and how to download the resume.

## Page structure and content

One responsive page, in this order:

1. **Introduction:** name, frontend title, 4 years 5 months of experience, and a short summary across healthcare, GIS/spatial information, and groupware.
2. **Resume download:** a direct download link to the supplied resume PDF, stored with the app assets.
3. **Skills:** React, React Native, TypeScript, JavaScript, UI/styling, state and API tools, 3D/GIS tools, operations tools, and learning-in-progress labels as described in the supplied portfolio/resume.
4. **Career:** 아이픽셀 (2024.09–2025.12), 신한항업 (2024.05–2024.09), 더존비즈온 (2020.09–2023.05), with concise role summaries.
5. **Projects:** all seven portfolio projects, ordered newest first, without decorative arrows or nonfunctional links:
   - Exercite Rehab: medical-device cybersecurity and approval requirements (2025.09–2025.11).
   - Exercise content back-office: 3D pose editor migration and UI/API work (2025.08–2025.09).
   - B2C retention: Program plans and daily missions, including the +2 percentage-point signup conversion result (2025.03–2025.08).
   - Android TV linked app PoC (2024.12–2025.02).
   - TwinSpace digital twin web platform (2024.05–2024.09).
   - Groupware app native migration: preserve the legacy editor core in WebView and rebuild app screens/navigation/API with React Native (2022.10–2023.05).
   - Common Editor mobile and customer customization (2020.09–2022.12).
6. **Education:** AI Innovator program, official course title “AI Developer 2.0: 생성형 AI부터 에이전트까지,” Seoul Youth Employment Academy College+ × Sookmyung Women's University, 2026.12.01–2027.02.03; 13 weeks, 298 hours, 80% practice; curriculum stages AI Literacy & Vibe Coding, AI Product Engineering, AI Backend Engineering, and Project-Based Learning.
7. **Certifications and language:** 정보처리기사 (2019.11), ADsP (2025.11), SQLD (2026.03), TOEIC Speaking AL (2026.02).
8. **Contact/footer:** no personal email, phone, address, or social URLs unless explicitly approved or supplied for display. A simple footer can identify the portfolio owner without inactive links.

## Public content and privacy

The user explicitly requested a public GitHub repository and a downloadable copy of the supplied resume PDF. The PDF will therefore be committed as a public website asset and served by the public Vercel deployment. The supplied resume contains personal contact details and address information; publishing the complete PDF is part of the user's request. Do not copy those details into extra page text beyond what is already in the downloadable PDF.

## Approaches

1. **Plain HTML and CSS (selected):** a semantic, responsive `index.html` plus a small stylesheet and resume asset. It keeps the one-page site simple, avoids unnecessary dependencies, and deploys to Vercel as static files. This is the user's chosen approach.
2. **Vite + React + TypeScript:** offers reusable UI components and demonstrates React implementation, but adds a build tool for a site that needs no interactive application behavior.
3. **Next.js:** supports richer routing and server features, but those are outside this one-page static portfolio's current needs.

## Constraints

- New repository name: `sesac_my_portfolio`.
- Repository visibility: public.
- Framework/language: plain HTML and CSS; no JavaScript unless a necessary browser-native behavior cannot be achieved otherwise.
- Deployment: connect the new GitHub repository to the user's Vercel account and deploy the static site to a Vercel-generated URL.
- Do not push any coursework files or existing `sesac-day03` history into the new repository.
- Use only source facts from the supplied portfolio/resume and the cited AI Innovator program page; mark any future portfolio/course outcomes as pending rather than inventing them.

## Decisions left to the builder

- Choose a compact, readable type scale and muted neutral palette with the already accepted lime accent.
- Use a responsive single-column flow on small screens and modest cards/grids where they improve scanning.
- Use semantic anchors for section navigation and for the resume download.
- Set an accessible page title, description, language, focus states, and sufficient contrast.
- Use the Vercel static deployment defaults for a root-level `index.html` project.
