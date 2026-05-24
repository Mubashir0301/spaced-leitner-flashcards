# Leitner Spaced Repetition Study Engine

This is a self-contained web application for managing study flashcards using the Leitner Spaced Repetition System. It is built natively in Python using FastAPI, SQLAlchemy (SQLite), and server-side Jinja2 templates.

## Prerequisites

- Python 3.8 or higher installed on your system.

## Setup Instructions

Run these commands from the root directory of this project (`d:\Dev_Project`).

### 1. Create a Virtual Environment

On Windows:
```cmd
python -m venv venv
```

On macOS/Linux:
```bash
python3 -m venv venv
```

### 2. Activate the Virtual Environment

On Windows (Command Prompt):
```cmd
venv\Scripts\activate.bat
```
On Windows (PowerShell):
```powershell
.\venv\Scripts\Activate.ps1
```

On macOS/Linux:
```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the Application

Launch the development server using Uvicorn:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 5. Access the Web Interface

Open your browser and navigate to:
[http://127.0.0.1:8000](http://127.0.0.1:8000)

The SQLite database file `flashcards.db` will be created automatically in the root directory upon server startup.
