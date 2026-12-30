from datetime import date, datetime, timezone
import json
from pathlib import Path

from flask import Flask, jsonify, request


# -----------------------------------------------------------------------------
# Application setup
# -----------------------------------------------------------------------------

app = Flask(__name__)

# Store courses.json in the same directory as this app.py file.
DATA_FILE = Path(__file__).parent / "courses.json"

VALID_STATUSES = {
    "Not Started",
    "In Progress",
    "Completed",
}

REQUIRED_FIELDS = [
    "name",
    "description",
    "target_date",
    "status",
]


# -----------------------------------------------------------------------------
# Custom error used for file-related problems
# -----------------------------------------------------------------------------

class StorageError(Exception):
    """Raised when courses.json cannot be read or written."""
    pass


# -----------------------------------------------------------------------------
# JSON file helper functions
# -----------------------------------------------------------------------------

def ensure_data_file():
    """
    Create courses.json automatically if it does not already exist.

    The initial contents are an empty JSON list because courses will be stored
    as a list of objects.
    """
    if not DATA_FILE.exists():
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as file:
                json.dump([], file, indent=4)
        except OSError as error:
            raise StorageError(
                f"Could not create data file: {error}"
            ) from error


def load_courses():
    """
    Read and return all courses from courses.json.

    Returns:
        list: A list of course dictionaries.

    Raises:
        StorageError: If the file cannot be created, read, or parsed.
    """
    ensure_data_file()

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            courses = json.load(file)

        # Make sure the JSON file contains a list.
        if not isinstance(courses, list):
            raise StorageError(
                "courses.json must contain a JSON list."
            )

        return courses

    except json.JSONDecodeError as error:
        raise StorageError(
            f"courses.json contains invalid JSON: {error}"
        ) from error

    except OSError as error:
        raise StorageError(
            f"Could not read courses.json: {error}"
        ) from error


def save_courses(courses):
    """
    Save all courses to courses.json.

    Args:
        courses: A list of course dictionaries.

    Raises:
        StorageError: If the file cannot be written.
    """
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(courses, file, indent=4)
            file.write("\n")
    except OSError as error:
        raise StorageError(
            f"Could not write to courses.json: {error}"
        ) from error


# -----------------------------------------------------------------------------
# Validation helper functions
# -----------------------------------------------------------------------------

def get_request_data():
    """
    Read JSON data from the request body.

    Returns:
        tuple: A tuple containing either:
            (data, None) when the request is valid
            (None, error_response) when the request is invalid
    """
    if not request.is_json:
        return None, (
            jsonify({
                "error": "Request body must use Content-Type: application/json"
            }),
            400,
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return None, (
            jsonify({
                "error": "Request body must contain a JSON object"
            }),
            400,
        )

    return data, None


def validate_course_data(data, require_all_fields=True):
    """
    Validate fields supplied for a course.

    Args:
        data: Dictionary received from the request body.
        require_all_fields: When True, all required fields must be present.
                            This is used for POST and PUT.

    Returns:
        dict or None:
            A dictionary containing an error message, or None if valid.
    """
    if require_all_fields:
        missing_fields = [
            field for field in REQUIRED_FIELDS
            if field not in data
        ]

        if missing_fields:
            return {
                "error": "Missing required fields",
                "fields": missing_fields,
            }

    # Validate fields that were supplied.
    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return {
                "error": "name is required and must be a non-empty string"
            }

    if "description" in data:
        if (
            not isinstance(data["description"], str)
            or not data["description"].strip()
        ):
            return {
                "error": (
                    "description is required and must be "
                    "a non-empty string"
                )
            }

    if "target_date" in data:
        target_date = data["target_date"]

        if not isinstance(target_date, str):
            return {
                "error": "target_date must be a string in YYYY-MM-DD format"
            }

        try:
            # date.fromisoformat validates the actual calendar date too.
            # For example, 2027-02-30 will be rejected.
            date.fromisoformat(target_date)

            # Ensure the format is exactly YYYY-MM-DD.
            if len(target_date) != 10:
                raise ValueError

        except ValueError:
            return {
                "error": "target_date must use the format YYYY-MM-DD"
            }

    if "status" in data:
        if data["status"] not in VALID_STATUSES:
            return {
                "error": "Invalid status value",
                "allowed_statuses": sorted(VALID_STATUSES),
            }

    return None


def generate_course_id(courses):
    """
    Generate the next course ID.

    The first course receives ID 1. Existing IDs are examined so that a new
    course receives a value higher than the current highest ID.
    """
    if not courses:
        return 1

    existing_ids = [
        course.get("id", 0)
        for course in courses
        if isinstance(course.get("id"), int)
    ]

    return max(existing_ids, default=0) + 1


def find_course(courses, course_id):
    """Find one course by its numeric ID."""
    return next(
        (course for course in courses if course.get("id") == course_id),
        None,
    )


# -----------------------------------------------------------------------------
# Error handlers
# -----------------------------------------------------------------------------

@app.errorhandler(StorageError)
def handle_storage_error(error):
    """Return a clear JSON response for file read/write problems."""
    return jsonify({
        "error": "Data storage error",
        "message": str(error),
    }), 500


@app.errorhandler(404)
def handle_not_found(error):
    """Return JSON instead of Flask's default HTML 404 response."""
    return jsonify({
        "error": "Endpoint not found"
    }), 404


@app.errorhandler(405)
def handle_method_not_allowed(error):
    """Return JSON when an unsupported HTTP method is used."""
    return jsonify({
        "error": "HTTP method not allowed"
    }), 405


# -----------------------------------------------------------------------------
# REST API routes
# -----------------------------------------------------------------------------

@app.route("/api/courses", methods=["POST"])
def create_course():
    """
    Add a new course.

    Required JSON fields:
    - name
    - description
    - target_date
    - status
    """
    data, error_response = get_request_data()

    if error_response:
        return error_response

    validation_error = validate_course_data(data)

    if validation_error:
        return jsonify(validation_error), 400

    courses = load_courses()

    course = {
        "id": generate_course_id(courses),
        "name": data["name"].strip(),
        "description": data["description"].strip(),
        "target_date": data["target_date"],
        "status": data["status"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    courses.append(course)
    save_courses(courses)

    return jsonify(course), 201


@app.route("/api/courses", methods=["GET"])
def get_courses():
    """Return all courses."""
    courses = load_courses()

    return jsonify(courses), 200

@app.route("/api/courses/stats", methods=["GET"])
def get_course_stats():
    """
    Return statistics about all courses.

    The response includes:
    - Total number of courses
    - Number of courses in each status category
    """
    courses = load_courses()

    # Start every status at zero so the response always includes
    # all supported statuses, even when no courses use a status.
    courses_by_status = {
        "Not Started": 0,
        "In Progress": 0,
        "Completed": 0,
    }

    # Count the status of each course.
    for course in courses:
        status = course.get("status")

        if status in courses_by_status:
            courses_by_status[status] += 1

    return jsonify({
        "total_courses": len(courses),
        "courses_by_status": courses_by_status,
    }), 200

@app.route("/api/courses/<int:course_id>", methods=["GET"])
def get_course(course_id):
    """Return one course by ID."""
    courses = load_courses()
    course = find_course(courses, course_id)

    if course is None:
        return jsonify({
            "error": "Course not found",
            "id": course_id,
        }), 404

    return jsonify(course), 200


@app.route("/api/courses/<int:course_id>", methods=["PUT"])
def update_course(course_id):
    """
    Replace an existing course.

    PUT requires all editable course fields:
    - name
    - description
    - target_date
    - status

    The ID and created_at values are kept from the original course.
    """
    data, error_response = get_request_data()

    if error_response:
        return error_response

    validation_error = validate_course_data(data)

    if validation_error:
        return jsonify(validation_error), 400

    courses = load_courses()
    course = find_course(courses, course_id)

    if course is None:
        return jsonify({
            "error": "Course not found",
            "id": course_id,
        }), 404

    # Update only the editable fields. The ID and creation timestamp should
    # not change when a course is updated.
    course["name"] = data["name"].strip()
    course["description"] = data["description"].strip()
    course["target_date"] = data["target_date"]
    course["status"] = data["status"]

    save_courses(courses)

    return jsonify(course), 200


@app.route("/api/courses/<int:course_id>", methods=["DELETE"])
def delete_course(course_id):
    """Delete a course by ID."""
    courses = load_courses()
    course = find_course(courses, course_id)

    if course is None:
        return jsonify({
            "error": "Course not found",
            "id": course_id,
        }), 404

    courses.remove(course)
    save_courses(courses)

    return jsonify({
        "message": "Course deleted successfully",
        "id": course_id,
    }), 200


# -----------------------------------------------------------------------------
# Application startup
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    # Create courses.json before starting the development server.
    # Any storage problem will be reported clearly in the terminal.
    try:
        ensure_data_file()
        print(f"Using data file: {DATA_FILE}")
    except StorageError as error:
        print(f"Startup error: {error}")

    app.run(debug=True)
