from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship, joinedload
from pydantic import BaseModel
from datetime import datetime
import os
import hashlib
import shutil
import io
import csv
import json

# Setup Database & Direktori Upload
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db/ticketing")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

os.makedirs("uploads", exist_ok=True)

# --- MODEL DATABASE ---
class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    fullname = Column(String(100))
    division = Column(String(50))
    username = Column(String(50), unique=True, index=True)
    password_hash = Column(String(100))
    role = Column(String(20), default="user")

class TicketDB(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150))
    description = Column(Text)
    priority = Column(String(20))
    status = Column(String(20), default="Open")
    attachment_url = Column(String(255), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.now)
    
    user = relationship("UserDB")
    comments = relationship("CommentDB", back_populates="ticket")

class CommentDB(Base):
    __tablename__ = "comments"
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(Text, nullable=True)
    attachment_url = Column(String(255), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    
    user = relationship("UserDB")
    ticket = relationship("TicketDB", back_populates="comments")

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str):
    return hashlib.sha256(password.encode()).hexdigest()

# --- WEBSOCKET MANAGER ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# --- SCHEMAS ---
class UserRegister(BaseModel):
    fullname: str
    division: str
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

# --- ROUTES AUTH ---
@app.post("/api/register")
def register(user: UserRegister, db: Session = Depends(get_db)):
    if db.query(UserDB).filter(UserDB.username == user.username).first():
        raise HTTPException(status_code=400, detail="Username sudah digunakan")
    new_user = UserDB(fullname=user.fullname, division=user.division, username=user.username, password_hash=hash_password(user.password), role="user")
    db.add(new_user)
    db.commit()
    return {"message": "Registrasi berhasil"}

@app.post("/api/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(UserDB).filter(UserDB.username == user.username, UserDB.password_hash == hash_password(user.password)).first()
    if not db_user:
        raise HTTPException(status_code=401, detail="Username atau password salah")
    return {"id": db_user.id, "username": db_user.username, "role": db_user.role, "fullname": db_user.fullname}

# --- ROUTES TICKET ---
@app.get("/api/tickets")
def get_active_tickets(page: int = 1, limit: int = 10, db: Session = Depends(get_db)):
    skip = (page - 1) * limit
    
    # Menghapus filter user_id agar semua tiket terlihat secara transparan
    query = db.query(TicketDB).options(joinedload(TicketDB.user)).filter(TicketDB.status != "Closed")
    total = query.count()
    tickets = query.order_by(TicketDB.id.asc()).offset(skip).limit(limit).all()
    
    # Mencari nomor antrean berikutnya (ID terbesar + 1)
    last_ticket = db.query(TicketDB).order_by(TicketDB.id.desc()).first()
    next_id = last_ticket.id + 1 if last_ticket else 1
    
    data = []
    for t in tickets:
        data.append({
            "id": t.id, "title": t.title, "description": t.description, "priority": t.priority, 
            "status": t.status, "attachment_url": t.attachment_url,
            "user_fullname": t.user.fullname, "user_division": t.user.division,
            "created_at": t.created_at.isoformat()
        })
    return {"total": total, "page": page, "limit": limit, "data": data, "next_id": next_id}

@app.get("/api/tickets/history")
def get_history_tickets(page: int = 1, limit: int = 10, db: Session = Depends(get_db)):
    skip = (page - 1) * limit
    query = db.query(TicketDB).options(joinedload(TicketDB.user)).filter(TicketDB.status == "Closed")
    total = query.count()
    
    # Tetap gunakan .asc() atau .desc() sesuai pengaturan terakhir Anda
    tickets = query.order_by(TicketDB.id.desc()).offset(skip).limit(limit).all()
    
    data = []
    for t in tickets:
        data.append({
            "id": t.id, 
            "title": t.title, 
            "priority": t.priority, 
            "status": t.status,
            "user_fullname": t.user.fullname, 
            "user_division": t.user.division,
            "created_at": t.created_at.isoformat(),
            "description": t.description,         # <-- Tambahan data deskripsi
            "attachment_url": t.attachment_url    # <-- Tambahan data lampiran
        })
    return {"total": total, "page": page, "limit": limit, "data": data}

@app.post("/api/tickets")
async def create_ticket(
    title: str = Form(...), description: str = Form(...), priority: str = Form(...),
    user_id: int = Form(...), file: UploadFile = File(None), db: Session = Depends(get_db)
):
    attachment_url = None
    if file:
        # Mengganti spasi dengan underscore dan mempertahankan nama asli file
        safe_filename = file.filename.replace(" ", "_")
        file_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{safe_filename}"
        
        file_path = f"uploads/{file_name}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        attachment_url = f"/uploads/{file_name}"

    new_ticket = TicketDB(title=title, description=description, priority=priority, user_id=user_id, attachment_url=attachment_url)
    db.add(new_ticket)
    db.commit()
    await manager.broadcast({"type": "refresh_tickets"})
    return {"message": "Tiket berhasil dibuat"}

@app.put("/api/tickets/{ticket_id}/status")
async def update_status(ticket_id: int, status: str = Form(...), db: Session = Depends(get_db)):
    ticket = db.query(TicketDB).filter(TicketDB.id == ticket_id).first()
    if ticket:
        ticket.status = status
        db.commit()
        await manager.broadcast({"type": "refresh_tickets"})
    return {"message": "Status diperbarui"}

# --- ROUTES COMMENTS & REPORT ---
@app.get("/api/tickets/{ticket_id}/comments")
def get_comments(ticket_id: int, db: Session = Depends(get_db)):
    comments = db.query(CommentDB).filter(CommentDB.ticket_id == ticket_id).order_by(CommentDB.created_at.asc()).all()
    result = [{
        "id": c.id, "message": c.message, "fullname": c.user.fullname, 
        "created_at": c.created_at.isoformat(), "user_id": c.user_id,
        "attachment_url": c.attachment_url, "is_read": c.is_read
    } for c in comments]
    return result

@app.post("/api/tickets/{ticket_id}/comments")
async def add_comment(
    ticket_id: int, user_id: int = Form(...), message: str = Form(""),
    file: UploadFile = File(None), db: Session = Depends(get_db)
):
    attachment_url = None
    if file:
        # Mengganti spasi dengan underscore dan mempertahankan nama asli file
        safe_filename = file.filename.replace(" ", "_")
        file_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{safe_filename}"
        
        file_path = f"uploads/{file_name}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        attachment_url = f"/uploads/{file_name}"

    new_comment = CommentDB(ticket_id=ticket_id, user_id=user_id, message=message, attachment_url=attachment_url)
    db.add(new_comment)
    db.commit()
    await manager.broadcast({"type": "refresh_comments", "ticket_id": ticket_id})
    return {"message": "Komentar ditambahkan"}

@app.put("/api/tickets/{ticket_id}/comments/read")
async def mark_comments_read(ticket_id: int, user_id: int = Form(...), db: Session = Depends(get_db)):
    comments = db.query(CommentDB).filter(CommentDB.ticket_id == ticket_id, CommentDB.user_id != user_id, CommentDB.is_read == False).all()
    if comments:
        for c in comments:
            c.is_read = True
        db.commit()
        await manager.broadcast({"type": "refresh_comments", "ticket_id": ticket_id})
    return {"message": "Pesan dibaca"}

@app.get("/api/reports/tickets")
def generate_report(start_date: str, end_date: str, db: Session = Depends(get_db)):
    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date + " 23:59:59", "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise HTTPException(status_code=400, detail="Format tanggal harus YYYY-MM-DD")

    query = db.query(TicketDB).options(joinedload(TicketDB.user)).filter(
        TicketDB.status == "Closed", TicketDB.created_at >= start_dt, TicketDB.created_at <= end_dt
    ).order_by(TicketDB.id.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID Tiket", "Judul", "Deskripsi", "Prioritas", "Status", "Nama Pembuat", "Divisi", "Tanggal Dibuat"])
    
    for t in query:
        writer.writerow([t.id, t.title, t.description, t.priority, t.status, t.user.fullname, t.user.division, t.created_at.strftime("%Y-%m-%d %H:%M:%S")])
    
    output.seek(0)
    response = StreamingResponse(output, media_type="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename=Laporan_Tiket_{start_date}_sd_{end_date}.csv"
    return response