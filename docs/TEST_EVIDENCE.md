# Test Evidence Register

Use one row per test execution. Enter the actual result after running it. Save screenshots, terminal output or exported Bruno results in an evidence folder and reference the exact filename. Never mark a test Pass without executing it.

| ID | Area | Test / steps | Expected result | Actual result | Pass/Fail | Tester | Date | Evidence |
|---|---|---|---|---|---|---|---|---|
| T01 | Registration | Register with valid unique details | Account created and signed in | [record] | [ ] | [name] | [date] | [file] |
| T02 | Registration | Register with existing email | Conflict message; no duplicate account | [record] | [ ] | [name] | [date] | [file] |
| T03 | Login | Sign in with correct credentials | User authenticated | [record] | [ ] | [name] | [date] | [file] |
| T04 | Login | Sign in with incorrect password | Generic authentication error | [record] | [ ] | [name] | [date] | [file] |
| T05 | Categories | Load categories | Available categories displayed | [record] | [ ] | [name] | [date] | [file] |
| T06 | Quiz | Start quiz in a populated category | Attempt and questions returned | [record] | [ ] | [name] | [date] | [file] |
| T07 | Quiz | Submit a valid selected option | Answer recorded | [record] | [ ] | [name] | [date] | [file] |
| T08 | Quiz | Submit same answer twice | Duplicate rejected | [record] | [ ] | [name] | [date] | [file] |
| T09 | Quiz | Submit option belonging to another question | Request rejected | [record] | [ ] | [name] | [date] | [file] |
| T10 | Scoring | Complete a quiz with known answers | Server score matches correct answers | [record] | [ ] | [name] | [date] | [file] |
| T11 | Ownership | Player A requests Player B's attempt | Not found/denied | [record] | [ ] | [name] | [date] | [file] |
| T12 | History | View signed-in player's attempts | Only own attempts shown | [record] | [ ] | [name] | [date] | [file] |
| T13 | Leaderboard | Complete quizzes using two test accounts | Completed scores ranked | [record] | [ ] | [name] | [date] | [file] |
| T14 | Authorisation | Player requests admin endpoint | Forbidden | [record] | [ ] | [name] | [date] | [file] |
| T15 | Admin | Admin adds category and question | Records appear in dashboard and database | [record] | [ ] | [name] | [date] | [file] |
| T16 | Admin | Admin edits category/question | Updated details persist | [record] | [ ] | [name] | [date] | [file] |
| T17 | Admin | Admin archives a question with history | Question is no longer served to new quizzes | [record] | [ ] | [name] | [date] | [file] |
| T18 | Admin | Admin suspends player | Suspended player cannot log in | [record] | [ ] | [name] | [date] | [file] |
| T19 | Admin | Admin deletes a category in use | Delete rejected | [record] | [ ] | [name] | [date] | [file] |
| T20 | Database | Restart app and reload data | Persisted records remain | [record] | [ ] | [name] | [date] | [file] |
| T21 | Reliability | Submit malformed JSON/missing fields | Controlled 4xx response; no crash | [record] | [ ] | [name] | [date] | [file] |
| T22 | Usability | Complete task on desktop and mobile viewport | Controls readable and usable | [record] | [ ] | [name] | [date] | [file] |
| T23 | Performance | Record response times with stated method and sample size | Meets group-agreed target | [record] | [ ] | [name] | [date] | [file] |

## Automated test record

- Command: `python -m pytest -q`
- Environment: [Python version, OS, dependency versions]
- Commit SHA: [SHA]
- Output: [paste actual output]
- CI workflow URL: [link]
