# ⚡ Quick Start Guide

## 🎯 Option 1: Automated Startup (Recommended)

**Run the startup script:**
```powershell
.\start-all-services.ps1
```

This will:
- ✅ Open 3 terminal windows automatically
- ✅ Start all services in the correct order
- ✅ Open your browser to http://localhost:3000

---

## 🎯 Option 2: Manual Startup

### Open 3 separate terminals and run:

**Terminal 1 - PDF Service:**
```powershell
cd pdf-service
venv\Scripts\activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Backend API:**
```powershell
cd backend
npm run dev
```

**Terminal 3 - Frontend:**
```powershell
cd frontend
npm run dev
```

Then open: **http://localhost:3000**

---

## 📊 Service Ports

| Service | Port | URL |
|---------|------|-----|
| Frontend | 3000 | http://localhost:3000 |
| Backend API | 5000 | http://localhost:5000 |
| PDF Service | 8000 | http://localhost:8000 |

---

## 🛑 How to Stop

Close the terminal windows or press `Ctrl + C` in each terminal.

---

## 🔍 Health Checks

- PDF Service: http://localhost:8000/docs
- Backend API: http://localhost:5000
- Frontend: http://localhost:3000

---

## 🆘 Troubleshooting

**Services won't start?**
1. Make sure ports 3000, 5000, 8000 are free
2. Check `backend/.env` has `PDF_SERVICE_URL="http://127.0.0.1:8000"`
3. Check `pdf-service/.env` has your API keys

**See detailed guide:** [START_PROJECT.md](./START_PROJECT.md)

---

## 🔑 API Keys

Currently loaded: **33 API keys** with automatic rotation enabled ✅

Add more keys in `pdf-service/.env`:
```
GEMINI_API_KEY_37=your_new_key
GEMINI_API_KEY_38=another_key
```

Restart PDF service to activate new keys.

---

**🎉 You're ready to go!**
