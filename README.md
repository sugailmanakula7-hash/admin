# 🧠 Sentiment Analysis Agent

> Production-ready full-stack application that analyses customer reviews using **DistilBERT**, **FastAPI**, **React 18**, and **MongoDB**.

---

## ✨ Features

| Category | Details |
|---|---|
| **NLP** | DistilBERT (SST-2) · Aspect extraction · Sarcasm detection · Multilingual detection |
| **Backend** | FastAPI · Async MongoDB (Motor) · JWT Auth · SlowAPI rate limiting · Swagger UI |
| **Frontend** | React 18 · Tailwind CSS · Recharts · Framer Motion · Dark AI dashboard theme |
| **Infra** | Docker Compose · Nginx · MongoDB Atlas ready · Render/Vercel deploy guides |

---

## 📁 Project Structure

```
sentiment-agent/
├── backend/
│   ├── app.py                  # FastAPI entry point
│   ├── config.py               # Pydantic settings
│   ├── database.py             # Motor async MongoDB
│   ├── seed_data.py            # Sample dataset loader
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── routes/
│   │   ├── auth.py             # /api/auth/*
│   │   ├── reviews.py          # /api/reviews/*
│   │   └── analysis.py         # /api/analyze, /api/insights
│   ├── services/
│   │   └── nlp_service.py      # DistilBERT pipeline
│   ├── models/
│   │   └── schemas.py          # Pydantic v2 models
│   └── utils/
│       ├── auth_utils.py       # JWT + bcrypt
│       └── nlp_utils.py        # Preprocessing, aspects, sarcasm
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── index.css
│   │   ├── context/AuthContext.jsx
│   │   ├── services/
│   │   │   ├── api.js          # Axios with JWT interceptor
│   │   │   └── reviewService.js
│   │   ├── components/
│   │   │   ├── Sidebar.jsx
│   │   │   ├── ReviewCard.jsx
│   │   │   ├── SentimentResultCard.jsx
│   │   │   ├── charts/ChartComponents.jsx
│   │   │   └── ui/UIComponents.jsx
│   │   └── pages/
│   │       ├── HomePage.jsx
│   │       ├── AuthPage.jsx
│   │       ├── SubmitPage.jsx
│   │       ├── ReviewsPage.jsx
│   │       └── AnalyticsPage.jsx
│   ├── Dockerfile
│   └── package.json
└── docker-compose.yml
```

---

## 🚀 Running Locally

### Prerequisites
- Python 3.11+
- Node.js 20+
- MongoDB 7 (or Docker)

---

### Option A – Docker Compose (recommended)

```bash
# 1. Clone / unzip the project
cd sentiment-agent

# 2. Copy and edit env (optional)
cp backend/.env.example backend/.env

# 3. Build and start
docker compose up --build

# 4. Seed sample data (in a second terminal)
docker exec sa_backend python seed_data.py

# 5. Open
#   Frontend  → http://localhost
#   Swagger   → http://localhost:8000/docs
```

> **Note:** The first build downloads the DistilBERT model (~250 MB). Subsequent starts are instant thanks to the `hf_cache` volume.

---

### Option B – Manual (no Docker)

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your MONGODB_URL and SECRET_KEY

# Seed sample data
python seed_data.py

# Run server
uvicorn app:app --reload --port 8000
```

#### Frontend

```bash
cd frontend

npm install

# Point at local backend (vite proxy handles /api → localhost:8000)
npm run dev
```

Open **http://localhost:3000**

---

## 🔑 API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/register` | No  | Create account |
| POST | `/api/auth/login`    | No  | Get JWT token  |
| GET  | `/api/auth/me`       | Yes | Current user   |
| POST | `/api/reviews/add-review` | Yes | Submit & analyse review |
| GET  | `/api/reviews/reviews`   | Yes | Paginated list with filters |
| GET  | `/api/reviews/reviews/{id}` | Yes | Single review + analysis |
| DELETE | `/api/reviews/reviews/{id}` | Yes | Delete review |
| POST | `/api/analyze`   | Yes | Ad-hoc analysis (no save) |
| GET  | `/api/insights`  | Yes | Aggregate analytics |

Full interactive docs: **http://localhost:8000/docs**

---

## 🗄️ MongoDB Schema

### `reviews`
```json
{
  "review_id": "uuid",
  "text": "string",
  "product": "string",
  "language": "en",
  "rating": 4.5,
  "timestamp": "ISODate",
  "user_id": "uuid"
}
```

### `analysis_results`
```json
{
  "review_id": "uuid",
  "sentiment": "positive|negative|neutral",
  "confidence": 0.94,
  "label_scores": { "POSITIVE": 0.94, "NEGATIVE": 0.06 },
  "aspects": [
    { "aspect": "quality", "sentiment": "positive", "score": 0.91 }
  ],
  "sarcasm_flag": false,
  "language": "en",
  "analysed_at": "ISODate"
}
```

---

## ☁️ Deployment

### Render (backend)

1. Create a **Web Service** → connect repo → root dir: `backend`
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
4. Add env vars: `MONGODB_URL`, `SECRET_KEY`, `DATABASE_NAME`

### Vercel (frontend)

1. Import frontend folder as a Vite project
2. Set env var: `VITE_API_URL=https://your-render-backend.onrender.com`
3. Deploy

### MongoDB Atlas

1. Create a free M0 cluster at https://cloud.mongodb.com
2. Copy the connection string into `MONGODB_URL`
3. Whitelist your server IP (or `0.0.0.0/0` for all)

---

## 🧪 Running Tests

```bash
cd backend
pytest -v
```

---

## 🔧 Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `MONGODB_URL` | `mongodb://localhost:27017` | MongoDB connection string |
| `DATABASE_NAME` | `sentiment_db` | Database name |
| `SECRET_KEY` | *(required)* | JWT signing key (32+ chars) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | JWT expiry (24h) |
| `MODEL_NAME` | `distilbert-base-uncased-finetuned-sst-2-english` | HuggingFace model |
| `RATE_LIMIT_PER_MINUTE` | `60` | Requests per IP per minute |

---

## 📄 License

MIT – feel free to use, modify and distribute.
