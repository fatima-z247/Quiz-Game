# D3 Submission Readiness Checklist

Use this checklist before the designated team member submits the Moodle artefacts. A checked box means the item has actually been completed and verified; it is not a statement that the item is already complete.

## 1. Release and reproducibility

- [ ] Confirm the submitted source is the agreed final version of the `main` branch.
- [ ] Download or clone the repository into a new, clean folder (not the developer's existing working folder).
- [ ] Confirm the clean folder contains `app.py`, `requirements.txt`, `.env.example`, `database/schema.sql`, `bruno/`, `static/`, `templates/`, `tests/`, and the documentation.
- [ ] Confirm the root README describes the actual final implementation and maps the D2 design to the final code.
- [ ] Confirm the Python version and dependencies against a clean installation.
- [ ] Create a new virtual environment and install only from `requirements.txt`.
- [ ] Create a local `.env` from `.env.example`; use a newly generated secret key. Never put real secrets in the ZIP.
- [ ] Initialise and seed a fresh database using the documented commands.
- [ ] Start the app and verify the health endpoint, registration, login, categories, quiz, scoring, history and leaderboard.
- [ ] Create an administrator using the documented command and verify administrator-only functions.
- [ ] Run `python -m pytest -q` and save the actual output with the commit SHA and Python version.
- [ ] Open the Bruno collection in Bruno, select the local environment, and run the requests. Save actual responses or screenshots as evidence.
- [ ] Verify the application still works after stopping and restarting the server.

## 2. ZIP contents and exclusions

Include the complete source and resources needed to recreate the application, including the Flask backend, HTML/CSS/JavaScript frontend, database schema/setup resources, Bruno collection, tests, documentation, and `requirements.txt`.

Do not include:
- `.venv/` or `venv/` (the tutor must create a fresh environment);
- `.git/` (unless the brief explicitly asks for repository history);
- `.env` or any file containing real secrets, passwords, tokens or personal data;
- local runtime databases in `instance/` (recreate the database from the schema and seed command);
- `__pycache__/`, `.pytest_cache/`, compiled Python files or editor temporary files.

Before creating the ZIP, inspect its contents and test it by extracting it into a different clean folder. Do not rely on the original development folder.

## 3. Functional and technical evidence

Capture genuine evidence for:
- [ ] Player registration and duplicate/invalid registration handling.
- [ ] Login, logout and invalid login handling.
- [ ] Category list and playable question counts.
- [ ] A complete quiz and server-calculated result.
- [ ] Previous attempts and leaderboard.
- [ ] Admin category and question creation/edit/archive.
- [ ] Admin user management and access restrictions.
- [ ] Database schema and relationships.
- [ ] Bruno requests and responses.
- [ ] Automated test output and GitHub Actions run.
- [ ] Responsive layout on a real browser viewport.
- [ ] Any performance/reliability measurements claimed in the report.

For each manual test, record the date, tester, environment, expected result, actual result, pass/fail and evidence filename in `docs/TEST_EVIDENCE.md`. Never fill in a pass result without running the test.

## 4. Design mapping and evaluation

- [ ] Include the original approved D2 requirements, architecture/design diagrams and ERD in the report or appendices.
- [ ] Map each D2 requirement to the actual implementation file, route/model and evidence.
- [ ] Explain differences between the original design and final implementation, including why each change was made.
- [ ] Evaluate functional and non-functional requirements using observed evidence, not assumptions.
- [ ] State limitations and realistic future improvements.
- [ ] Check that every claim in the video can be demonstrated in the submitted ZIP.

## 5. Referencing and AI acknowledgement

- [ ] Identify all non-original text, images, icons, diagrams and other material used in the website.
- [ ] Add Harvard-style citations for those materials and make the website's References page accessible.
- [ ] If no external website text or images were used, confirm that honestly; do not invent references.
- [ ] Complete `AI_USAGE.md` in line with the university's AI policy, identifying how AI assistance was used and what the team independently reviewed and tested.

## 6. Team and individual contribution evidence

Every member must provide their correct name and student ID and explain their actual contribution to:
- database design and implementation;
- web-service/backend design and implementation;
- testing and evaluation.

Add real commit/PR links, files/functions worked on, tests personally executed and evidence. The proposed allocation in `docs/TEAM_CONTRIBUTIONS.md` is not proof of completed work. Do not attribute work to a member unless they confirm it and can explain it.

## 7. Video and Moodle submission

- [ ] Keep the group presentation within the 20-minute maximum.
- [ ] Include introductions, names and student IDs, project requirements, original design, working demonstration, code-level explanation, database/backend/frontend, testing/evaluation, design-versus-implementation reflection, limitations and learning reflection.
- [ ] Every member speaks about their own genuine contribution and can explain the relevant work.
- [ ] Upload the final video to the approved university Microsoft Stream/student OneDrive location.
- [ ] Set permissions so tutors can view and download the video; test access using an appropriate separate account or university sharing check.
- [ ] Put the video URL in the required Word document.
- [ ] Have the designated member submit the Word document and ZIP to Moodle.
- [ ] Do not edit or replace the video after submitting the link unless the tutor explicitly instructs the group to do so.

## Final release rule

The project is ready only when a clean-machine install, the documented feature checks, the automated tests and the evidence review have all been completed. Keep a copy of the exact ZIP and source commit that were submitted.
