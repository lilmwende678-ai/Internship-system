# Internship Management System

A Django web application that connects students, companies and administrators
for managing internship placements.

## Features

**Students:** register, browse and search internships, apply with a cover letter,
track application status, upload a CV and submit weekly internship reports.

**Companies:** register (admin approval required), post and edit internships,
review applications, shortlist, select or reject students, and give feedback on
intern reports.

**Administrators:** approve or reject companies, add, deactivate or delete
accounts, monitor all internships and applications, and generate printable
reports and CSV exports.

## Technology

- Python 3.12+ and Django 6.1
- SQLite database
- Bootstrap 5 and Bootstrap Icons

## Setup (Windows)

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open http://127.0.0.1:8000/

## User roles

| Role | How the account is created |
|---|---|
| Student | Registers on the website, or is added by an administrator |
| Company | Registers on the website and waits for approval, or is added by an administrator |
| Administrator | Created with `python manage.py createsuperuser` |