# CodeCraftHub

CodeCraftHub is a beginner-friendly learning platform API built with Python and Flask.

It allows developers to track courses they want to learn, including:

- Course name
- Course description
- Target completion date
- Current learning status
- Creation timestamp

This project focuses on teaching the basics of REST APIs, including HTTP methods, JSON data, URL routes, status codes, validation, and file-based data storage.

## Technology Used

- Python
- Flask
- JSON text file for storage
- `curl` for testing API requests

CodeCraftHub does not use:

- A database
- Authentication
- User accounts
- A frontend interface

---

# Features

CodeCraftHub supports the following features:

- Create a new course
- View all courses
- View one course by ID
- Update an existing course
- Delete a course
- Automatically generate course IDs
- Automatically generate creation timestamps
- Validate required fields
- Validate target dates
- Validate course status values
- Store course data in `courses.json`
- Automatically create `courses.json` if it does not exist
- Return helpful JSON error messages
- Handle missing courses
- Handle invalid JSON file errors
- Handle file read and write errors

Allowed course statuses are:

```text
Not Started
In Progress
Completed