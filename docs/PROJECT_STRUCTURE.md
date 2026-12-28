# Project Structure

This repository is being organized to make the Serverless Student Management System easier to understand and reproduce.

## Planned layout

```text
serverless-student-management-system/
├── README.md
├── .gitignore
├── lambda/
│   └── lambda_function.py
├── docs/
│   ├── PROJECT_STRUCTURE.md
│   └── API_TESTING.md
└── tests/
    └── (automated tests to be added)
```

## Important

The deployed Lambda function is currently in the AWS account. Its complete source has not yet been exported into this repository, so the `lambda/lambda_function.py` file is intentionally not fabricated here.

To add the real source safely:

1. Open AWS Console → Lambda → `StudentManagementFunction` in region `us-east-1`.
2. Open the **Code** tab and download/export the function code (or copy the complete `lambda_function.py` source).
3. Review it and remove any hard-coded credentials, tokens, or private values.
4. Share the source file in this chat. I can then check it and commit the actual code to this repository.

Do not put AWS access keys, secret keys, session tokens, passwords, or real student records in GitHub.

## Deployment configuration

The project currently uses these AWS resource names in the learning environment:

- Lambda: `StudentManagementFunction`
- DynamoDB: `Students`
- S3: `vimal-student-files-2026`
- Region: `us-east-1`

Keep environment-specific values configurable rather than embedding credentials in source code. Before publishing deployment scripts, review IAM permissions and ensure no secrets are included.
