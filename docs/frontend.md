# Frontend overview

Stack: React, Vite, React Router. Talks to the backend only through the REST API (`VITE_API_URL`). The JWT is stored in `localStorage` and sent as `Authorization: Bearer <token>`.

| Route | Page | Requirement |
|---|---|---|
| `/login`, `/register` | Authentication, role selection (candidate / HR) | FR-01, FR-02 |
| `/` | Dashboard: stats, score chart, interview history, delete | FR-11, FR-12 |
| `/cvs` | Upload (PDF), list and delete CVs | FR-03 |
| `/interviews/new` | Job title and description, CV selection, question generation | FR-04, FR-05 |
| `/interviews/:id` | Questions, text answers, AI feedback, overall score | FR-06, FR-08 |
| `/profile` | Account info and log out | FR-01 |

Not built yet: voice answers (FR-07, FR-09, FR-10) and HR pages (FR-13 to FR-15), which depend on backend endpoints.

Errors from the backend (`{ success: false, error: { code, message } }`) are shown to the user as the `message` text. An invalid token redirects to the login page.