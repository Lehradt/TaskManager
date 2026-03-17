# Trainingsplaner

Ein persönlicher Aufgaben- und Trainingsplaner mit Kalenderansicht, Timer-Fokus-Modus und wiederkehrenden Aufgaben.

---

## Versionen

| Version | Beschreibung | Eignung |
|---------|-------------|---------|
| **Backend** (`app.py` + `index.html`) | Flask-Server + SQLite-Datenbank | Selbst-Hosting, mehrere Geräte, dauerhafter Datenspeicher |
| **Frontend-only** (`trainingsplaner-standalone.html`) | Reine HTML-Datei, Daten im Browser | Lokal öffnen, kein Server nötig, nur ein Gerät |

---

## Lokal starten (Backend-Version)

### Voraussetzungen
- Python 3.10 oder neuer
- pip

### Schritte

```bash
# 1. Abhängigkeiten installieren
pip install -r requirements.txt

# 2. Server starten
python app.py

# 3. Browser öffnen
# → http://localhost:5000
```

Die Datenbank (`tasks.db`) wird automatisch beim ersten Start erstellt.

---

## Kostenlos 24/7 hosten

### Option 1 – Render (empfohlen, kostenlos)

**render.com** bietet einen kostenlosen Web-Service-Plan, der 24/7 läuft.

#### Schritte:

1. **GitHub-Repository erstellen**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   ```
   → Auf [github.com/new](https://github.com/new) ein neues Repo erstellen und pushen:
   ```bash
   git remote add origin https://github.com/DEIN-NAME/trainingsplaner.git
   git push -u origin main
   ```

2. **Render-Account erstellen**
   → [render.com](https://render.com) → „Get Started for Free" → mit GitHub anmelden

3. **Neuen Web Service anlegen**
   - Dashboard → „New +" → „Web Service"
   - GitHub-Repository auswählen
   - Einstellungen:
     ```
     Name:         trainingsplaner
     Runtime:      Python 3
     Build Command: pip install -r requirements.txt
     Start Command: python app.py
     ```
   - Plan: **Free** auswählen
   - → „Create Web Service"

4. **Fertig!** Render gibt eine URL wie `https://trainingsplaner.onrender.com`

> **Hinweis:** Beim kostenlosen Render-Plan schläft der Server nach 15 Minuten Inaktivität ein. Erster Aufruf danach dauert ~30 Sekunden. Für echte 24/7-Verfügbarkeit: kostenpflichtiger Plan ($7/Monat).

> **Datenbank:** Auf dem kostenlosen Render-Plan gehen SQLite-Daten beim Neustart verloren. Für persistente Daten → Render PostgreSQL Database (ebenfalls kostenlos verfügbar, Anleitung unten).

---

### Option 2 – Railway (kostenlos mit GitHub-Login)

**railway.app** — einfachstes Deployment, $5 Guthaben/Monat gratis.

#### Schritte:

1. **railway.app** öffnen → „Login with GitHub"

2. „New Project" → „Deploy from GitHub repo"

3. Repository auswählen → Railway erkennt Python automatisch

4. Umgebungsvariable setzen:
   - Variables → `PORT` = `5000`

5. In `app.py` den Port wie folgt anpassen (einmalig):
   ```python
   port = int(os.environ.get('PORT', 5000))
   app.run(host='0.0.0.0', port=port)
   ```

6. Deploy → eigene URL erhalten (z.B. `https://trainingsplaner.up.railway.app`)

---

### Option 3 – PythonAnywhere (kostenlos, immer online)

**pythonanywhere.com** — komplett kostenloser Plan, Flask-Unterstützung, dauerhaft online.

#### Schritte:

1. Kostenlos registrieren auf [pythonanywhere.com](https://www.pythonanywhere.com)

2. **Files** → alle Projektdateien hochladen (`app.py`, `index.html`, `requirements.txt`)

3. **Bash-Konsole** öffnen:
   ```bash
   pip install flask
   ```

4. **Web** → „Add a new web app"
   - Framework: **Flask**
   - Python-Version: **3.10**
   - Source code: `/home/DEIN-NAME/`
   - WSGI file anpassen – die Zeile `from flask_app import app as application` ersetzen durch:
     ```python
     import sys
     sys.path.insert(0, '/home/DEIN-NAME')
     from app import app as application
     ```

5. Reload → `https://DEIN-NAME.pythonanywhere.com`

---

### Option 4 – Fly.io (kostenlos, Docker-basiert)

**fly.io** — 3 kleine VMs dauerhaft kostenlos.

#### Schritte:

1. `flyctl` installieren: [fly.io/docs/getting-started/installing-flyctl](https://fly.io/docs/getting-started/installing-flyctl/)

2. Anmelden:
   ```bash
   fly auth signup
   ```

3. `Dockerfile` erstellen:
   ```dockerfile
   FROM python:3.11-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install -r requirements.txt
   COPY . .
   EXPOSE 8080
   CMD ["python", "app.py"]
   ```

   In `app.py` Port auf `8080` ändern:
   ```python
   app.run(host='0.0.0.0', port=8080)
   ```

4. Deployen:
   ```bash
   fly launch
   fly deploy
   ```

---

## Dauerhafter Datenspeicher auf Render (PostgreSQL)

1. Render Dashboard → „New +" → „PostgreSQL" → Free Plan

2. Connection String kopieren (beginnt mit `postgresql://...`)

3. `requirements.txt` ergänzen:
   ```
   psycopg2-binary>=2.9
   ```

4. In `app.py` die SQLite-Verbindung durch PostgreSQL ersetzen – bei Bedarf als Issue melden.

---

## Projektstruktur

```
trainingsplaner/
├── app.py                          # Flask-Backend
├── index.html                      # Frontend (API-Version)
├── trainingsplaner-standalone.html # Frontend-Only (localStorage)
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Features

- Kalenderansicht mit Monatsnavigation
- Aufgaben mit Datum, Uhrzeit, Timer, Tags, Notiz
- Wiederkehrende Aufgaben (täglich bis monatlich)
- Lösch-Optionen: nur diesen Tag / ab heute / komplett
- Timer-Fokus-Ansicht mit Kreisfortschritt
- Erledigt-Markierung mit Popup
- Responsiv (Desktop + Mobil)
