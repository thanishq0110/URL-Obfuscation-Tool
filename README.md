# URL Obfuscation Tool

This is a Flask web app to:
- Obfuscate URLs
- De-obfuscate URLs
- Analyze URL risk with Gemini AI (with fallback rules)
- Save history of obfuscated URLs

## What this app does

### Obfuscation levels
- Level 1: Base64
- Level 2: Base64 + ROT13
- Level 3: AES-256 encryption

### Security analysis
- Uses Gemini 2.5 Flash-Lite when API is available
- Uses built-in fallback rules when Gemini is unavailable

### History
- Saves original URL, obfuscated value, level, and time
- Lets you copy and delete entries from the History tab

## Quick setup

### 1. Open project folder
```bash
cd <project-folder>
```

### 2. Activate virtual environment
```bash
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set environment values
Edit `.env` and set:
```env
FLASK_SECRET_KEY=your-strong-secret-key
GEMINI_API_KEY=your-gemini-api-key
```

Note: `GEMINI_API_KEY` is optional. If missing or quota is exceeded, fallback analysis is used.

### 5. Run the app
```bash
python app.py
```

### 6. Open in browser
- http://localhost:5000

## How to use

### Obfuscate URL
1. Go to Obfuscate tab
2. Enter URL
3. Choose level
4. Click Obfuscate URL

### De-obfuscate URL
1. Go to De-obfuscate tab
2. Paste obfuscated text
3. Choose the same level used to obfuscate
4. For Level 3, enter the correct key
5. Click De-obfuscate URL

### Analyze URL
1. Enter URL in Obfuscate tab
2. Click Analyze Security
3. Read risk, indicators, and suggested level

### View history
1. Open History tab
2. Copy or delete entries as needed

## Main files

- `app.py`: Flask routes and app startup
- `analyzer.py`: Gemini + fallback URL analysis
- `obfuscator.py`: Obfuscation and de-obfuscation logic
- `db.py`: History storage in JSON
- `templates/index.html`: Main UI
- `static/style.css`: Styles
- `static/script.js`: Frontend logic
- `requirements.txt`: Python dependencies

## Common issues

### `python: command not found`
Use:
```bash
python3 app.py
```
or run with venv Python:
```bash
".venv/bin/python" app.py
```

### Security insight shows fallback
Possible reasons:
- Gemini API key missing
- Gemini API key invalid
- Gemini quota exceeded
- Temporary Gemini service issue

The app will continue working with fallback rules.

### De-obfuscation returns error
Check:
- Correct level is selected
- Full obfuscated text is pasted
- Correct Level 3 key is provided

## Notes

- Level 1 and 2 are lightweight obfuscation, not strong encryption.
- Use Level 3 for sensitive URLs.
- Keep Level 3 keys private.

## Project

URL Obfuscation Tool
