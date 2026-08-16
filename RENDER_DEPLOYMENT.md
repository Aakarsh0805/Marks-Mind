# Render Deployment

## Render Blueprint
This project includes `render.yaml`. Push the project to GitHub and create a new Blueprint in Render using that repository.

## Manual settings
Build command:
`./build.sh`

Start command:
`gunicorn student_prediction.wsgi:application`

Environment variables:
- `SECRET_KEY`: secure random value
- `DEBUG`: `False`
- `DATABASE_URL`: Render PostgreSQL connection string

The application uses SQLite automatically when `DATABASE_URL` is not set (useful for local development) and PostgreSQL when `DATABASE_URL` is provided on Render.

After the first successful deployment, create a Django superuser from the Render Shell:
`python manage.py createsuperuser`
