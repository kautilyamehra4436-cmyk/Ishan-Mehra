# Gate 1 Test Plan

Record PASS/FAIL and evidence for each check. Do not mark the gate PASS until all required checks pass.

| ID | Test | Expected result | Status |
|---|---|---|---|
| T01 | Open index.html on desktop browser | UI loads; no API key prompt | NOT RUN |
| T02 | Open index.html on Android Chrome | Responsive layout; controls usable | NOT RUN |
| T03 | Submit blank business idea | Helpful validation message | NOT RUN |
| T04 | Score a sample idea with all values 3 | Score is 15/25; caveat shown | NOT RUN |
| T05 | Finance: price 200, variable 80, units 50, fixed 1000 | Revenue 10000; costs 5000; operating surplus 5000; break-even 9 sales | NOT RUN |
| T06 | Finance: price <= variable cost | Break-even explanation shown; no division error | NOT RUN |
| T07 | Create, complete and delete task | State updates correctly | NOT RUN |
| T08 | Create and delete lead | State updates correctly | NOT RUN |
| T09 | Reload browser | Tasks and leads persist locally | NOT RUN |
| T10 | Export JSON, clear only after backup, import JSON | Data round-trips correctly | NOT RUN |
| T11 | Serve via HTTPS/localhost, install and go offline | App shell loads from cache | NOT RUN |
| T12 | Inspect source/network panel | No third-party API calls | NOT RUN |

## Safety
Never test destructive clearing with the only copy of user data. Export a backup first.
