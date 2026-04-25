from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

from app.routes import router

app = FastAPI(
    title="ZuluShare",
    description="Ukupha ukukhathala - Secure File Sharing Portal",
    version="0.1.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routes
app.include_router(router)

@app.get("/health")
async def health():
    return {"status": "healthy", "message": "ZuluShare is running 🔐"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)