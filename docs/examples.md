# Example requests

Start the server first: `uvicorn app.main:app --reload`

```bash
# 1. List own interviews (200)
curl -i -H "Authorization: Bearer user-a-token" http://127.0.0.1:8000/api/v1/interviews

# 2. User A reads User B's interview (404)
curl -i -H "Authorization: Bearer user-a-token" http://127.0.0.1:8000/api/v1/interviews/interview_3

# 3. Admin reads any interview (200)
curl -i -H "Authorization: Bearer admin-token" http://127.0.0.1:8000/api/v1/interviews/interview_3

# 4. Non-existent ID (404)
curl -i -H "Authorization: Bearer user-a-token" http://127.0.0.1:8000/api/v1/interviews/interview_999

# 5. Missing token (401)
curl -i http://127.0.0.1:8000/api/v1/interviews

# 6. Invalid token (401)
curl -i -H "Authorization: Bearer wrong-token" http://127.0.0.1:8000/api/v1/interviews

# 7. Validation error (400)
curl -i -X POST -H "Authorization: Bearer user-a-token" -H "Content-Type: application/json" \
  -d '{"jobTitle":"","extra":1}' http://127.0.0.1:8000/api/v1/interviews

# 8. Create (201)
curl -i -X POST -H "Authorization: Bearer user-a-token" -H "Content-Type: application/json" \
  -d '{"jobTitle":"QA Intern","jobDescription":"Testing web applications"}' \
  http://127.0.0.1:8000/api/v1/interviews

# 9. Update (200)
curl -i -X PUT -H "Authorization: Bearer user-a-token" -H "Content-Type: application/json" \
  -d '{"jobTitle":"Senior Analyst","jobDescription":"SQL and dashboards","mode":"text","status":"in_progress","score":null}' \
  http://127.0.0.1:8000/api/v1/interviews/interview_2

# 10. Update a completed interview (409)
curl -i -X PUT -H "Authorization: Bearer user-a-token" -H "Content-Type: application/json" \
  -d '{"jobTitle":"Backend Intern","jobDescription":"Python and REST","mode":"text","status":"completed","score":90}' \
  http://127.0.0.1:8000/api/v1/interviews/interview_1

# 11. User B deletes User A's interview (404)
curl -i -X DELETE -H "Authorization: Bearer user-b-token" http://127.0.0.1:8000/api/v1/interviews/interview_1

# 12. Delete own interview (200)
curl -i -X DELETE -H "Authorization: Bearer user-a-token" http://127.0.0.1:8000/api/v1/interviews/interview_2

# 13. Method not allowed (405)
curl -i -X POST -H "Authorization: Bearer user-a-token" http://127.0.0.1:8000/api/v1/interviews/interview_1

# 14. HTML greeting page
curl -i http://127.0.0.1:8000/api/v1/greeting
```