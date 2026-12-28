# API Testing Guide

Use Postman or another HTTP client with the base URL shown in the main README.

## Suggested test sequence

1. **Register a student** — `POST /students`. Save the returned `student_id`.
2. **List students** — `GET /students`.
3. **Record attendance** — `POST /attendance` with the saved ID, a date, and one of `Present`, `Absent`, or `Late`.
4. **Add marks** — `POST /marks` with `student_id`, `subject`, numeric `score`, and numeric `max_score`.
5. **Retrieve marks** — `GET /marks/{student_id}`.
6. **Request an upload URL** — `POST /upload-url`; use the returned URL in a separate `PUT` request with the exact content type used when requesting the URL.
7. **Request a download URL** — `POST /download-url` with the student ID and returned object key.

## Local unit tests

From the repository root, create and activate a virtual environment, then install development dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
pytest -q
```

These unit tests mock DynamoDB interactions; they do not call AWS or create billable cloud resources.

## Notes

- Use synthetic/demo student data only. The deployed API currently has no authentication configured.
- Presigned URLs expire after five minutes in the current Lambda implementation.
- Never commit real student data, presigned URLs, or AWS credentials.
