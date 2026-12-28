# Serverless Student Management System

A hands-on AWS serverless project for managing student registration, attendance, marks, and private student document uploads/downloads.

## Project overview

This project uses managed AWS services instead of a traditional server. API requests are sent from Postman (or another HTTP client) to Amazon API Gateway. API Gateway invokes an AWS Lambda function, which reads and writes student records in DynamoDB and creates time-limited S3 presigned URLs for document transfer.

## Architecture

```mermaid
flowchart LR
    Client[Postman / HTTP Client] --> API[Amazon API Gateway - HTTP API]
    API --> Lambda[AWS Lambda - Python]
    Lambda --> DB[(Amazon DynamoDB - Students)]
    Lambda --> S3[(Amazon S3 - Private Student Documents)]
    Client -. upload/download using temporary URL .-> S3
```

## AWS services

| Service | Purpose |
|---|---|
| Amazon API Gateway (HTTP API) | Exposes the REST-style API routes |
| AWS Lambda (Python 3.13) | Runs the application logic without managing servers |
| Amazon DynamoDB | Stores student profiles, attendance, and marks |
| Amazon S3 | Stores student documents privately |
| AWS IAM | Controls permissions for the Lambda execution role |

## Implemented API routes

Base URL for the current learning deployment:

`https://hd34vu8n60.execute-api.us-east-1.amazonaws.com`

| Method | Route | Purpose |
|---|---|---|
| POST | `/students` | Register a student |
| GET | `/students` | List students |
| POST | `/attendance` | Record attendance |
| POST | `/marks` | Add marks |
| GET | `/marks/{student_id}` | Retrieve marks for a student |
| POST | `/upload-url` | Generate a temporary S3 upload URL |
| POST | `/download-url` | Generate a temporary S3 download URL |

### Example requests

#### 1. Register a student

```http
POST /students
Content-Type: application/json
```

```json
{
  "name": "Demo Student",
  "email": "demo@example.com",
  "course": "AWS and DevOps"
}
```

The API returns a generated `student_id`. Use that ID in the following requests.

#### 2. List students

```http
GET /students
```

#### 3. Record attendance

```http
POST /attendance
Content-Type: application/json
```

```json
{
  "student_id": "YOUR_STUDENT_ID",
  "date": "2026-12-28",
  "status": "Present"
}
```

#### 4. Add marks

```http
POST /marks
Content-Type: application/json
```

```json
{
  "student_id": "YOUR_STUDENT_ID",
  "subject": "Cloud Computing",
  "score": 85,
  "max_score": 100
}
```

#### 5. Retrieve marks

```http
GET /marks/YOUR_STUDENT_ID
```

#### 6. Generate an upload URL

```http
POST /upload-url
Content-Type: application/json
```

```json
{
  "student_id": "YOUR_STUDENT_ID",
  "filename": "sample-document.pdf",
  "content_type": "application/pdf"
}
```

Use the returned presigned URL in a separate **PUT** request. In Postman, select **Body → binary** and choose the PDF file. Copy the returned object key for the download step.

#### 7. Generate a download URL

```http
POST /download-url
Content-Type: application/json
```

```json
{
  "student_id": "YOUR_STUDENT_ID",
  "object_key": "OBJECT_KEY_FROM_UPLOAD_RESPONSE"
}
```

Open the returned temporary download URL in a browser to view the document.

## AWS deployment details

The current demonstration deployment is in AWS region `us-east-1`.

- API Gateway HTTP API: `api1`
- Lambda function: `StudentManagementFunction`
- DynamoDB table: `Students` (partition key: `student_id`, String)
- S3 bucket: `vimal-student-files-2026` (Block Public Access enabled)

These names describe the learning environment used for the demonstration. If you deploy your own copy, create your own resources and update the application configuration accordingly.

## Testing

The API was exercised with Postman for student creation/listing, attendance, marks, and document upload/download. Expected successful responses include HTTP `201` for student creation and HTTP `200` for the other successful operations.

## Security notes

- The current API is a learning/demo deployment and does **not** have an API authorizer configured. Do not use it with real student personal information.
- Keep the S3 bucket private and Block Public Access enabled.
- Presigned URLs are temporary bearer links. Do not publish them, commit them, or share them publicly.
- Never commit AWS access keys, secret keys, session tokens, passwords, or other credentials.
- Before production use, add authentication and authorization, validate ownership of each student/document, tighten IAM permissions, add input validation and monitoring, and review privacy/data-retention requirements.

## Cost awareness

AWS usage may incur charges depending on service usage, account eligibility, and current pricing. Check the AWS Billing dashboard and service pricing before leaving resources running. Delete resources you no longer need after the learning exercise.

## Repository contents

This repository currently documents the deployed project architecture, API contract, testing workflow, and operational notes. The Lambda source code and reproducible deployment configuration still need to be added to make the deployment fully reproducible from this repository.

## Future improvements

- Add authentication and role-based access.
- Add student-specific authorization checks.
- Add automated tests and infrastructure-as-code.
- Add structured logging, alarms, and improved error handling.
- Add a frontend for students and administrators.

## Author

**Vimal Sarathi**  
GitHub: [@vimal288](https://github.com/vimal288)  
Portfolio: [AWS & DevOps Portfolio](https://vimal288.github.io/vimal-aws-devops-portfolio/)
