# 🚀 DimBalooning Project - Startup Guide

Complete guide to run the DimBalooning application with all services.

---

## 📋 Prerequisites

Before starting, ensure you have:
- ✅ Node.js (v16+) and npm installed
- ✅ Python (3.10+) installed
- ✅ Git installed

---

## 🎯 Quick Start (3 Services)

The project has **3 services** that need to run simultaneously:

1. **PDF Service** (Python/FastAPI) - Port 8000
2. **Backend API** (Node.js/Express) - Port 5000  
3. **Frontend** (React/Vite) - Port 3000

---

## 📝 Step-by-Step Instructions

### **Step 1: Start PDF Service (Python) - FIRST**

Open **Terminal 1** (PowerShell):

```powershell
# Navigate to pdf-service directory
cd pdf-service

# Activate virtual environment
venv\Scripts\activate

# Start the PDF service
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Expected Output:**
```
✅ [Key Loader] Loaded 36 numbered API keys (GEMINI_API_KEY_1 to GEMINI_API_KEY_36)
⚠️  [Key Loader] Removed 3 duplicate key(s)
🔑 [API Keys] Loaded 33 key(s) from numbered (GEMINI_API_KEY_1, GEMINI_API_KEY_2, ...)
🔄 [API Keys] Rotation enabled with 33 keys
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started server process [xxxxx]
INFO:     Application startup complete.
```

✅ **PDF Service is ready on http://127.0.0.1:8000**

---

### **Step 2: Start Backend API (Node.js) - SECOND**

Open **Terminal 2** (PowerShell):

```powershell
# Navigate to backend directory
cd backend

# Start the backend server
npm run dev
```

**Expected Output:**
```
🚀 Manufacturing Inspection API Server running on port 5000
🔗 Python PDF Microservice configured at http://127.0.0.1:8000
```

✅ **Backend API is ready on http://localhost:5000**

---

### **Step 3: Start Frontend (React) - THIRD**

Open **Terminal 3** (PowerShell):

```powershell
# Navigate to frontend directory
cd frontend

# Start the frontend development server
npm run dev
```

**Expected Output:**
```
VITE v5.4.21  ready in 3764 ms

➜  Local:   http://localhost:3000/
➜  Network: use --host to expose
➜  press h + enter to show help
```

✅ **Frontend is ready on http://localhost:3000**

---

## 🌐 Access the Application

Once all three services are running:

**Open your browser and go to:** 
### 👉 **http://localhost:3000**

---

## 🔍 Verify Everything is Working

### Check Services Status:

1. **PDF Service Health Check:**
   ```
   http://localhost:8000/docs
   ```
   (Should show FastAPI interactive documentation)

2. **Backend API Health Check:**
   ```
   http://localhost:5000
   ```
   (Should show backend is running)

3. **Frontend:**
   ```
   http://localhost:3000
   ```
   (Should show the DimBalooning application)

---

## 🛑 How to Stop Services

Press `Ctrl + C` in each terminal window to stop the respective service.

Or close the terminal windows.

---

## 🔄 Restart Services

If you need to restart:

1. **Stop all services** (Ctrl + C in each terminal)
2. **Start again** following the order:
   - PDF Service → Backend → Frontend

---

## ⚠️ Common Issues & Solutions

### Issue 1: PDF Service won't start
**Error:** `ModuleNotFoundError: No module named 'mupdf'`

**Solution:**
```powershell
cd pdf-service
venv\Scripts\activate
pip uninstall pymupdf -y
pip install pymupdf==1.24.11 --only-binary=:all:
```

---

### Issue 2: Backend can't connect to PDF Service
**Error:** `PDF Service fetchPdfInfo error: connect ECONNREFUSED 127.0.0.1:8001`

**Solution:**
Check `backend/.env` file and ensure:
```
PDF_SERVICE_URL="http://127.0.0.1:8000"
```
(Should be port 8000, not 8001)

---

### Issue 3: Port already in use
**Error:** `EADDRINUSE: address already in use :::3000`

**Solution:**
Kill the process using that port:
```powershell
# Find process using port 3000 (or 5000, 8000)
netstat -ano | findstr :3000

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F
```

---

### Issue 4: API Keys not loading
**Error:** `No valid API keys found!`

**Solution:**
Check `pdf-service/.env` file has your API keys:
```
GEMINI_API_KEY_1=your_key_here
GEMINI_API_KEY_2=your_key_here
...
```

---

## 📊 API Key Rotation Status

The system currently has:
- **33 unique API keys** loaded
- **Automatic rotation** enabled
- **Handles 429 and 503 errors** with failover

You can add more keys dynamically:
```
GEMINI_API_KEY_37=new_key_here
GEMINI_API_KEY_38=another_key_here
```
Just restart the PDF service to pick up new keys.

---

## 🎉 You're All Set!

The application should now be running at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- PDF Service: http://localhost:8000

Upload a PDF and watch the magic happen! 🎨

---

## 📞 Need Help?

If you encounter any issues:
1. Check all three terminals for error messages
2. Verify all services are running
3. Check the Common Issues section above
4. Ensure all dependencies are installed

---

**Happy Ballooning! 🎈**
