# Mergington High School API

A FastAPI application for extracurricular activities and school announcements.

## Features

- View and filter extracurricular activities
- Sign in as a teacher to manage activity registrations
- Publish, schedule, edit, and delete school announcements
- Automatically hide announcements before their optional start date and after their required expiration date

## Getting Started

Install the dependencies and start the application from the project environment. MongoDB must be available at `mongodb://localhost:27017/`.

```sh
pip install -r requirements.txt
uvicorn src.app:app --reload
```

Open the site at http://localhost:8000. Interactive API documentation is available at http://localhost:8000/docs.

## API Endpoints

| Method | Endpoint | Description | Access |
| ------ | -------- | ----------- | ------ |
| GET | `/activities` | List activities with optional day and time filters | Public |
| GET | `/activities/days` | List days with scheduled activities | Public |
| POST | `/activities/{activity_name}/signup` | Register a student for an activity | Teacher username required |
| POST | `/activities/{activity_name}/unregister` | Remove a student from an activity | Teacher username required |
| POST | `/auth/login` | Sign in with a JSON body containing `username` and `password`; sets an HTTP-only session cookie | Public |
| GET | `/auth/check-session` | Return the signed-in teacher for the current browser session | Signed in |
| POST | `/auth/logout` | Revoke the current session and clear its cookie | Public |
| GET | `/announcements` | List currently active announcements | Public |
| GET | `/announcements/manage` | List active, upcoming, and expired announcements | Signed in |
| POST | `/announcements` | Create an announcement | Signed in |
| PUT | `/announcements/{announcement_id}` | Update an announcement | Signed in |
| DELETE | `/announcements/{announcement_id}` | Delete an announcement | Signed in |

Announcement create/update requests use JSON with a `title`, `message`, and required `expiration_date` (`YYYY-MM-DD`). `start_date` (`YYYY-MM-DD`) is optional and cannot be later than the expiration date.

Activities, teachers, announcements, and server-side login sessions are stored in MongoDB. The application adds sample activities, teacher accounts, and an announcement when their corresponding collections are empty.
