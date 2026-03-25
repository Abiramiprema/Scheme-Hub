# SchemeHub (Django)

A simple Django web app that collects a user's details and shows which schemes they are eligible for based on configurable eligibility rules.

## Run locally (Windows / PowerShell)

```powershell
cd "c:\Users\abira\OneDrive\Desktop\scheme hub"
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver
```

Then open `http://127.0.0.1:8000/`.

## Add/Update schemes

Edit `schemes/scheme_registry.py` and add schemes with an `eligibility` dict.

Eligibility rules are evaluated by `schemes/eligibility.py`.

