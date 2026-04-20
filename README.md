# 🏟️ StadiumFlow

**Real-time Crowd Management & Venue Coordination System**

StadiumFlow is a web application that enables stadium operations teams to manage crowd flow in real time using a "staff-as-sensors" model. Staff update occupancy numbers and report incidents from the field, while fans see live routing recommendations on an interactive map.

---

## Features

| View | Purpose |
|------|---------|
| **Fan View** (`/`) | Live map with color-coded gates, wait times, recommended entry gate |
| **Ops Dashboard** (`/dashboard`) | KPI cards, zone editing, incident management, task assignment |
| **Staff Panel** (`/staff`) | Filter tasks by name, mark done, report incidents from the field |

- 🗺️ Interactive Leaflet.js map (OpenStreetMap — no API key required)
- 🔄 Auto-polling every 8 seconds for live updates
- 🟢🟡🔴 Dynamic status badges based on occupancy ratios
- 📱 Mobile-first responsive design
- 🌙 Dark-mode dashboard aesthetic

---

## Tech Stack

- **Backend:** Python 3.12, Flask 3.0.3
- **Database:** SQLite (file-based, auto-initialized)
- **Frontend:** HTML5, Vanilla JS, Leaflet.js, Custom CSS
- **Production Server:** Gunicorn
- **Deployment:** Docker → Google Cloud Run

---

## Run Locally

```bash
# 1. Clone the repo
git clone https://github.com/<your-username>/StadiumFlow.git
cd StadiumFlow

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
python app.py
```

Open [http://localhost:8080](http://localhost:8080) in your browser.

---

## Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit — StadiumFlow"
git branch -M main
git remote add origin https://github.com/<your-username>/StadiumFlow.git
git push -u origin main
```

---

## Deploy to Google Cloud Run

Make sure you have the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) installed and a project selected.

```bash
# Deploy directly from source (Cloud Build + Cloud Run)
gcloud run deploy stadiumflow \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --port 8080
```

> **Note:** SQLite data is ephemeral on Cloud Run. For persistent storage, mount a Cloud Storage FUSE volume or switch to Cloud SQL.

---

## Project Structure

```
StadiumFlow/
├── app.py               # Flask backend + DB init + API routes
├── requirements.txt
├── Dockerfile
├── .gitignore
├── README.md
└── templates/
    ├── base.html         # Layout + CSS design system + toast JS
    ├── fan.html          # Fan-facing live map & recommendations
    ├── dashboard.html    # Operations dashboard
    └── staff.html        # Field staff panel
```

---

## License

MIT
