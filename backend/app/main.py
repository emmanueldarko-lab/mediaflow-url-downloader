from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.database.connection import Base, engine
from app.api import auth, videos, processing, downloads, admin

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Universal Media Processor API", version="1.0.0",
              description="Rights-aware media processing for user-authorized files.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=True,
                   allow_methods=["GET","POST","DELETE"], allow_headers=["Authorization","Content-Type"],
                   expose_headers=["Content-Disposition", "X-Download-Filename"])
app.include_router(auth.router, prefix="/api")
app.include_router(videos.router, prefix="/api")
app.include_router(processing.router, prefix="/api")
app.include_router(downloads.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
@app.get("/health")
def health(): return {"status":"ok"}
