# Job Sources Research

| Source | Access Method | Restrictions / Limitations | Suitable for Aggregator? | Verification Status | Official Documentation |
|---|---|---|---|---|---|
| LinkedIn | Official API / Partner access | Public job scraping is restricted | Limited | Restricted 🔒 | [LinkedIn Developer](https://developer.linkedin.com/) |
| Naukri | Official partnerships / API access | Automated scraping may violate terms | Limited | Unverified ❌ | [Naukri](https://www.naukri.com/) |
| Indeed | Publisher / Partner access | Access subject to platform terms | Limited | Unverified ❌  | [Indeed](https://docs.indeed.com/) |
| Handshake | Official integrations | API access may require institutional partnership | Limited | Restricted 🔒 | [Handshake](https://joinhandshake.com/) |
| Glassdoor | Partner / API access | API usage requires compliance with access terms | Limited | Restricted🔒 | [Glassdoor](https://www.glassdoor.com/developer/index.htm) |
| Wellfound | Check permitted public access | No confirmed general public jobs API | Needs research | Unverified ❌ | [Wellfound](https://wellfound.com/) |
| Greenhouse | Public Job Board API | Company-specific board tokens | Yes | Verified ✔️ | [Greenhouse API Docs](https://developers.greenhouse.io/job-board.html) |
| Lever | Public Postings API | Company-specific site identifiers | Yes | Verified ✔️  | [Lever API Docs](https://github.com/lever/postings-api) |
| Foundit | Official access / partnerships | No confirmed general public jobs API | Needs research | Unverified ❌ | [Foundit](https://www.foundit.in/) |
| Google for Jobs | JobPosting structured data | Not a general public jobs API | Yes, through permitted source pages | Verified ✔️  | [Google JobPosting Docs](https://developers.google.com/search/docs/appearance/structured-data/job-posting) |

## Key Findings

- Greenhouse and Lever provide accessible public job-listing APIs.
- Major job platforms often restrict automated collection.
- Google for Jobs relies on JobPosting structured data.
- API availability does not automatically grant permission for aggregation.

## Project Decision

Prioritize Greenhouse, Lever, Ashby, SmartRecruiters and permitted JobPosting JSON-LD sources for future integrations.