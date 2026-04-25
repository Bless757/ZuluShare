from fastapi import APIRouter, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse, FileResponse
from pathlib import Path
import shutil
import uuid
import json

from .crypto import FileEncryptor

router = APIRouter()

encryptor = FileEncryptor()
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

DATA_FILE = Path("file_storage.json")

def load_storage():
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                print(f"✅ Loaded {len(data)} share entries")
                return data
        except:
            return {}
    print("ℹ️ Starting with empty storage")
    return {}

def save_storage(storage):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(storage, f, indent=2)
        print(f"✅ Saved {len(storage)} share entries")
    except Exception as e:
        print(f"⚠️ Save error: {e}")

file_storage = load_storage()

# ====================== HOMEPAGE ======================
@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return HTMLResponse("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>ZuluShare - Ukupha ukukhathala</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    </head>
    <body class="bg-gray-50 min-h-screen">
        <div class="max-w-2xl mx-auto pt-16 px-6">
            <div class="text-center mb-12">
                <div class="flex justify-center mb-4">
                    <span class="text-6xl">🔐</span>
                </div>
                <h1 class="text-5xl font-bold text-emerald-600">ZuluShare</h1>
                <p class="text-xl text-gray-600 mt-2">Ukupha ukukhathala</p>
                <p class="text-gray-500">Secure • Encrypted • Private File Sharing</p>
            </div>

            <div class="bg-white rounded-3xl shadow-xl p-10">
                <form action="/upload" method="post" enctype="multipart/form-data">
                    <div class="border-2 border-dashed border-emerald-400 rounded-2xl p-12 text-center hover:border-emerald-600 transition cursor-pointer" onclick="document.getElementById('fileInput').click()">
                        <i class="fas fa-cloud-upload-alt text-6xl text-emerald-500 mb-4"></i>
                        <p class="text-xl font-medium">Drop your file here or click to select</p>
                        <input type="file" name="file" id="fileInput" class="hidden" required>
                    </div>

                    <div class="mt-8">
                        <label class="block text-sm font-medium text-gray-700 mb-2">Optional Password (recommended)</label>
                        <input type="password" name="password" placeholder="Enter password to protect this file" 
                               class="w-full px-5 py-4 border border-gray-300 rounded-2xl focus:outline-none focus:border-emerald-500">
                    </div>

                    <button type="submit" class="mt-8 w-full bg-emerald-600 hover:bg-emerald-700 text-white font-semibold py-5 rounded-2xl text-lg transition">
                        🔒 Encrypt & Generate Secure Link
                    </button>
                </form>
            </div>

            <div class="text-center mt-8">
                <a href="/files" class="text-emerald-600 hover:underline">View All Uploaded Files →</a>
            </div>
        </div>
    </body>
    </html>
    """)

# ====================== UPLOAD ======================
@router.post("/upload")
async def upload_file(file: UploadFile = File(...), password: str = Form(None)):
    try:
        temp_path = UPLOAD_DIR / file.filename
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        encrypted_path = encryptor.encrypt_file(str(temp_path))
        share_id = str(uuid.uuid4())[:12]

        file_storage[share_id] = {
            "encrypted_path": str(encrypted_path),
            "original_filename": file.filename,
            "password": password.strip() if password and password.strip() else None,
            "upload_time": str(uuid.uuid4())  # simple timestamp placeholder
        }
        save_storage(file_storage)

        if temp_path.exists():
            temp_path.unlink()

        return HTMLResponse(f"""
        <div style="text-align:center;margin-top:120px;">
            <h1 style="color:#10b981;font-size:2.5rem;">✅ File Secured!</h1>
            <p style="margin:20px 0;">Share ID: <strong>{share_id}</strong></p>
            <p>File: {file.filename}</p>
            <a href="/share/{share_id}" style="display:inline-block;margin-top:30px;background:#10b981;color:white;padding:15px 40px;border-radius:9999px;text-decoration:none;">
                Go to Share Page →
            </a>
        </div>
        """)

    except Exception as e:
        return HTMLResponse(f"<h2>Error: {str(e)}</h2>", status_code=500)

# ====================== SHARE & DOWNLOAD ======================
@router.get("/share/{share_id}")
async def share_page(share_id: str):
    if share_id not in file_storage:
        return HTMLResponse("<h2 style='color:red;text-align:center;margin-top:100px;'>File not found or expired</h2>")

    data = file_storage[share_id]
    return HTMLResponse(f"""
    <div style="text-align:center;margin-top:100px;">
        <h1 style="color:#10b981;">🔓 File Ready</h1>
        <p>Share ID: <strong>{share_id}</strong></p>
        <form action="/download/{share_id}" method="post" style="margin-top:30px;">
            <input type="password" name="password" placeholder="Enter password if set" style="padding:12px;width:300px;border-radius:8px;border:1px solid #ddd;">
            <br><br>
            <button type="submit" style="background:#10b981;color:white;padding:15px 40px;border:none;border-radius:9999px;">
                Download & Decrypt File
            </button>
        </form>
        <a href="/" style="display:block;margin-top:40px;color:#10b981;">← Upload Another File</a>
    </div>
    """)

@router.post("/download/{share_id}")
async def download_file(share_id: str, password: str = Form(None)):
    if share_id not in file_storage:
        return HTMLResponse("<h2 style='color:red'>File not found</h2>", status_code=404)

    data = file_storage[share_id]
    if data.get("password") and (not password or password.strip() != data["password"]):
        return HTMLResponse("<h2 style='color:red'>Incorrect password</h2>", status_code=403)

    try:
        decrypted_path = encryptor.decrypt_file(data["encrypted_path"])
        return FileResponse(path=decrypted_path, filename=data["original_filename"])
    except Exception as e:
        return HTMLResponse(f"<h2>Decryption failed: {str(e)}</h2>", status_code=500)

# ====================== DASHBOARD ======================
@router.get("/files", response_class=HTMLResponse)
async def files_dashboard():
    files_list = ""
    for sid, data in file_storage.items():
        files_list += f"""
        <div style="border:1px solid #ddd; padding:15px; margin:10px 0; border-radius:8px;">
            <strong>{data['original_filename']}</strong><br>
            Share ID: <code>{sid}</code><br>
            <a href="/share/{sid}" style="color:#10b981;">View Share Link</a>
        </div>
        """

    return HTMLResponse(f"""
    <div style="max-width:800px;margin:40px auto;padding:20px;">
        <h1 style="color:#10b981;">📁 Uploaded Files ({len(file_storage)})</h1>
        {files_list if files_list else "<p>No files uploaded yet.</p>"}
        <br>
        <a href="/" style="color:#10b981;">← Back to Upload</a>
    </div>
    """)