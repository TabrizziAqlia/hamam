from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
import psycopg2
from datetime import datetime
from contextlib import contextmanager
import os

app = FastAPI(title="Academic Service", version="1.0.0")

# ============================================================
# CORS
# ============================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# DATABASE CONFIG
# ============================================================
DB_CONFIG = {
    # FIX: localhost diganti supaya bisa jalan di Docker
    'host': os.getenv('DB_HOST', 'host.docker.internal'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'products'),
    'user': os.getenv('DB_USER', 'productuser'),
    'password': os.getenv('DB_PASSWORD', 'productpass')
}

@contextmanager
def get_db_connection():
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

# ============================================================
# MODEL
# ============================================================
class Mahasiswa(BaseModel):
    nim: str
    nama: str
    jurusan: str
    angkatan: int = Field(ge=0)

# ============================================================
# STARTUP CHECK
# ============================================================
@app.on_event("startup")
async def startup_event():
    try:
        with get_db_connection() as conn:
            print("Academic Service: Connected to PostgreSQL")
    except Exception as e:
        print(f"PostgreSQL connection error: {e}")

# ============================================================
# HEALTH CHECK
# ============================================================
@app.get("/health")
async def health_check():
    return {
        "status": "Academic Service is running",
        "timestamp": datetime.now().isoformat()
    }

# ============================================================
# GET SEMUA MAHASISWA
# ============================================================
@app.get("/api/acad/mahasiswa")
async def get_mahasiswas():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            query = "SELECT nim, nama, jurusan, angkatan FROM mahasiswa;"
            cursor.execute(query)
            rows = cursor.fetchall()

            return [
                {"nim": r[0], "nama": r[1], "jurusan": r[2], "angkatan": r[3]}
                for r in rows
            ]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================
# GET SEMUA NILAI MAHASISWA
# ============================================================
@app.get("/api/acad/nilai")
async def get_nilai():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            query = "SELECT id, nim, matkul, sks, nilai FROM nilai;"
            cursor.execute(query)
            rows = cursor.fetchall()

            return [
                {
                    "id": r[0],
                    "nim": r[1],
                    "matkul": r[2],
                    "sks": r[3],
                    "nilai": r[4],
                }
                for r in rows
            ]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================
# GET IPS MAHASISWA BERDASARKAN NIM
# ============================================================
@app.get("/api/acad/ips/{nim}")
async def hitung_ips(nim: str):
    bobot = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "E": 0.0}

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            query = "SELECT sks, nilai FROM nilai WHERE nim = %s;"
            cursor.execute(query, (nim,))
            rows = cursor.fetchall()

            if not rows:
                raise HTTPException(status_code=404, detail="Nilai tidak ditemukan")

            total_sks = 0
            total_bobot = 0

            for sks, nilai in rows:
                if nilai not in bobot:
                    raise HTTPException(status_code=400, detail=f"Nilai {nilai} tidak valid")

                total_sks += sks
                total_bobot += sks * bobot[nilai]

            ips = total_bobot / total_sks

            return {
                "nim": nim,
                "total_sks": total_sks,
                "ips": round(ips, 2)
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
