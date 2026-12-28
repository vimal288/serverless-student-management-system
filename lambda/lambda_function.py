import json
import boto3
import uuid
import os
from datetime import datetime, timezone
from decimal import Decimal
from botocore.exceptions import ClientError

# ==========================================
# AWS CONNECTIONS
# ==========================================

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("Students")

s3 = boto3.client("s3")
S3_BUCKET = "vimal-student-files-2026"


# ==========================================
# RESPONSE FUNCTION
# ==========================================

def response(status_code, data):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
        },
        "body": json.dumps(data, default=decimal_default)
    }


def decimal_default(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError(f"Cannot serialize {type(value)}")


def get_body(event):
    body = event.get("body") or "{}"

    if event.get("isBase64Encoded"):
        import base64
        body = base64.b64decode(body).decode("utf-8")

    return json.loads(body)


# ==========================================
# MAIN LAMBDA HANDLER
# ==========================================

def lambda_handler(event, context):

    try:

        method = event.get("httpMethod") or event.get(
            "requestContext", {}
        ).get("http", {}).get("method", "GET")

        path = event.get("rawPath") or event.get("path", "/")
        path = path.rstrip("/") or "/"

        # CORS PREFLIGHT
        if method == "OPTIONS":
            return response(200, {"message": "OK"})

        # ==================================
        # 1. REGISTER STUDENT
        # ==================================

        if method == "POST" and path == "/students":

            data = get_body(event)

            name = data.get("name")
            email = data.get("email")
            course = data.get("course")

            if not all([name, email, course]):
                return response(400, {
                    "error": "Name, email and course are required"
                })

            student_id = str(uuid.uuid4())

            student = {
                "student_id": student_id,
                "name": name,
                "email": email,
                "course": course,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "attendance": [],
                "marks": []
            }

            table.put_item(Item=student)

            return response(201, {
                "message": "Student registered successfully",
                "student": student
            })

        # ==================================
        # 2. GET ALL STUDENTS
        # ==================================

        if method == "GET" and path == "/students":

            students = []
            result = table.scan()

            students.extend(result.get("Items", []))

            while "LastEvaluatedKey" in result:
                result = table.scan(
                    ExclusiveStartKey=result["LastEvaluatedKey"]
                )
                students.extend(result.get("Items", []))

            return response(200, {
                "students": students,
                "count": len(students)
            })

        # ==================================
        # 3. GET STUDENT MARKS
        # ==================================

        if method == "GET" and path.startswith("/marks/"):

            student_id = path.split("/")[-1]

            result = table.get_item(
                Key={"student_id": student_id}
            )

            student = result.get("Item")

            if not student:
                return response(404, {
                    "error": "Student not found"
                })

            return response(200, {
                "student_id": student_id,
                "marks": student.get("marks", [])
            })

        # ==================================
        # 4. GET ONE STUDENT
        # ==================================

        if method == "GET" and path.startswith("/students/"):

            student_id = path.split("/")[-1]

            result = table.get_item(
                Key={"student_id": student_id}
            )

            student = result.get("Item")

            if not student:
                return response(404, {
                    "error": "Student not found"
                })

            return response(200, {
                "student": student
            })

        # ==================================
        # 5. RECORD ATTENDANCE
        # ==================================

        if method == "POST" and path == "/attendance":

            data = get_body(event)

            student_id = data.get("student_id")
            status = data.get("status")

            date = data.get("date") or datetime.now(
                timezone.utc
            ).date().isoformat()

            if not student_id or status not in [
                "Present", "Absent", "Late"
            ]:
                return response(400, {
                    "error": "Valid student_id and status required"
                })

            record = {
                "date": date,
                "status": status
            }

            table.update_item(
                Key={"student_id": student_id},
                UpdateExpression=(
                    "SET attendance = list_append("
                    "if_not_exists(attendance, :empty), :record)"
                ),
                ExpressionAttributeValues={
                    ":empty": [],
                    ":record": [record]
                },
                ConditionExpression="attribute_exists(student_id)"
            )

            return response(200, {
                "message": "Attendance recorded",
                "attendance": record
            })

        # ==================================
        # 6. ADD EXAMINATION MARKS
        # ==================================

        if method == "POST" and path == "/marks":

            data = get_body(event)

            student_id = data.get("student_id")
            subject = data.get("subject")
            score = data.get("score")
            max_score = data.get("max_score", 100)

            if not student_id or not subject:
                return response(400, {
                    "error": "student_id and subject are required"
                })

            try:
                score = Decimal(str(score))
                max_score = Decimal(str(max_score))
            except Exception:
                return response(400, {
                    "error": "Score and max_score must be numbers"
                })

            if (
                not score.is_finite()
                or not max_score.is_finite()
                or max_score <= 0
                or score < 0
                or score > max_score
            ):
                return response(400, {
                    "error": "Invalid examination marks"
                })

            mark = {
                "subject": subject,
                "score": score,
                "max_score": max_score
            }

            table.update_item(
                Key={"student_id": student_id},
                UpdateExpression=(
                    "SET marks = list_append("
                    "if_not_exists(marks, :empty), :record)"
                ),
                ExpressionAttributeValues={
                    ":empty": [],
                    ":record": [mark]
                },
                ConditionExpression="attribute_exists(student_id)"
            )

            return response(200, {
                "message": "Marks added successfully",
                "marks": mark
            })

        # ==================================
        # 7. GENERATE S3 DOCUMENT UPLOAD URL
        # ==================================

        if method == "POST" and path == "/upload-url":

            data = get_body(event)

            student_id = data.get("student_id")
            filename = data.get("filename")
            content_type = data.get(
                "content_type",
                "application/pdf"
            )

            if (
                not isinstance(student_id, str)
                or not student_id.strip()
                or not isinstance(filename, str)
                or not filename.strip()
            ):
                return response(400, {
                    "error": "Valid student_id and filename are required"
                })

            allowed_types = [
                "application/pdf",
                "image/jpeg",
                "image/png"
            ]

            if content_type not in allowed_types:
                return response(400, {
                    "error": "Only PDF, JPEG and PNG files are allowed"
                })

            safe_filename = os.path.basename(filename)

            if (
                safe_filename != filename
                or filename in [".", ".."]
                or "\\" in filename
                or len(filename) > 200
            ):
                return response(400, {
                    "error": "Invalid filename"
                })

            result = table.get_item(
                Key={"student_id": student_id}
            )

            if "Item" not in result:
                return response(404, {
                    "error": "Student not found"
                })

            object_key = (
                f"student-documents/{student_id}/"
                f"{uuid.uuid4()}-{safe_filename}"
            )

            upload_url = s3.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": S3_BUCKET,
                    "Key": object_key,
                    "ContentType": content_type
                },
                ExpiresIn=300
            )

            return response(200, {
                "message": "Upload URL generated successfully",
                "upload_url": upload_url,
                "object_key": object_key,
                "expires_in": 300
            })

        # ==================================
        # 8. SECURE DOCUMENT DOWNLOAD URL
        # ==================================

        if method == "POST" and path == "/download-url":

            data = get_body(event)

            student_id = data.get("student_id")
            object_key = data.get("object_key")

            if (
                not isinstance(student_id, str)
                or not student_id.strip()
                or not isinstance(object_key, str)
                or not object_key.strip()
            ):
                return response(400, {
                    "error": "Valid student_id and object_key are required"
                })

            expected_prefix = f"student-documents/{student_id}/"

            if not object_key.startswith(expected_prefix):
                return response(403, {
                    "error": "Access denied"
                })

            student_result = table.get_item(
                Key={"student_id": student_id},
                ConsistentRead=True
            )

            if "Item" not in student_result:
                return response(404, {
                    "error": "Student not found"
                })

            download_url = s3.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": S3_BUCKET,
                    "Key": object_key
                },
                ExpiresIn=300
            )

            return response(200, {
                "message": "Download URL generated successfully",
                "download_url": download_url,
                "expires_in": 300
            })

        # ==================================
        # FINAL 404 RESPONSE
        # ==================================

        return response(404, {
            "error": "API endpoint not found"
        })

    # ======================================
    # AWS ERROR HANDLING
    # ======================================

    except ClientError as error:

        error_code = error.response["Error"]["Code"]

        if error_code == "ConditionalCheckFailedException":
            return response(404, {
                "error": "Student not found"
            })

        print("AWS error:", error)

        return response(500, {
            "error": "AWS service error"
        })

    except Exception as error:

        print("Application error:", error)

        return response(500, {
            "error": "Internal server error"
        })
