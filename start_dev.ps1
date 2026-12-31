# Start Redis (Assumes it's in your PATH, otherwise provide full path)
Start-Process redis-server -WindowStyle Minimized

# Start Celery Worker
Start-Process .\venv\Scripts\celery.exe -ArgumentList "-A epsilon_systems worker --loglevel=info -P solo" -WindowStyle Normal

# Start Django Server
Start-Process .\venv\Scripts\python.exe -ArgumentList "manage.py runserver" -WindowStyle Normal

# Start Streamlit App
Start-Process .\venv\Scripts\streamlit.exe -ArgumentList "run app.py" -WindowStyle Normal

Write-Host "All development services started."