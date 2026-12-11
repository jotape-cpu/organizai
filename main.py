import hashlib
import secrets
from datetime import datetime, timedelta
from typing import List

import requests as http_requests
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import text
from sqlalchemy.orm import Session

from database import Base, engine, get_db
import models
import schemas

Base.metadata.create_all(bind=engine)

with engine.connect() as conn:
    for col_sql in [
        "ALTER TABLE tasks ADD COLUMN location_name VARCHAR",
        "ALTER TABLE tasks ADD COLUMN latitude FLOAT",
        "ALTER TABLE tasks ADD COLUMN longitude FLOAT",
    ]:
        try:
            conn.execute(text(col_sql))
            conn.commit()
        except Exception:
            conn.rollback()

SECRET_KEY = "organizai_secret_key_change_in_production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7
GOOGLE_CLIENT_ID = "560685519209-a69ehibf9seoh9cesg0jjg56aeplo29r.apps.googleusercontent.com"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

app = FastAPI(title="Organizai API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", include_in_schema=False)
def serve_frontend():
    return FileResponse("index.html")

def get_password_hash(password: str) -> str:
    salt = "organizai_secure_salt_2026"
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000,
    ).hex()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return get_password_hash(plain_password) == hashed_password

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

@app.post("/api/auth/register", response_model=schemas.Token)
def register(user_data: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user_data.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="E-mail já cadastrado.")

    hashed_pwd = get_password_hash(user_data.password)
    new_user = models.User(name=user_data.name, email=user_data.email, hashed_password=hashed_pwd)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    access_token = create_access_token(data={"sub": new_user.email})
    return {"access_token": access_token, "token_type": "bearer", "user": new_user}

@app.post("/api/auth/login", response_model=schemas.Token)
def login(login_data: schemas.UserLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == login_data.email).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="E-mail ou senha incorretos.")

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer", "user": user}

@app.post("/api/auth/google", response_model=schemas.Token)
def google_login(google_data: schemas.GoogleLogin, db: Session = Depends(get_db)):
    resp = http_requests.get(
        "https://oauth2.googleapis.com/tokeninfo",
        params={"id_token": google_data.credential},
        timeout=10,
    )
    if resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Token do Google inválido ou expirado.")

    info = resp.json()
    if info.get("aud") != GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=400, detail="Cliente Google não autorizado.")

    email = info.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="E-mail não fornecido pelo Google.")

    name = info.get("name") or email.split("@")[0]

    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        random_pwd = get_password_hash(secrets.token_hex(32))
        user = models.User(name=name, email=email, hashed_password=random_pwd)
        db.add(user)
        db.commit()
        db.refresh(user)

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer", "user": user}

@app.post("/api/auth/reset-password")
def reset_password(reset_data: schemas.PasswordReset, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == reset_data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="E-mail não encontrado.")

    user.hashed_password = get_password_hash(reset_data.new_password)
    db.commit()
    return {"message": "Senha atualizada com sucesso."}

@app.get("/api/auth/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user

@app.get("/api/tasks", response_model=List[schemas.TaskResponse])
def get_tasks(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(models.Task).filter(models.Task.user_id == current_user.id).all()

@app.post("/api/tasks", response_model=schemas.TaskResponse)
def create_task(task_data: schemas.TaskCreate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = models.Task(
        user_id=current_user.id,
        title=task_data.title,
        date=task_data.date,
        time=task_data.time,
        priority=task_data.priority,
        status=task_data.status,
        category=task_data.category,
        location_name=task_data.location_name,
        latitude=task_data.latitude,
        longitude=task_data.longitude,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    for sub in task_data.subtasks:
        subtask = models.Subtask(task_id=task.id, title=sub.title, is_done=sub.is_done)
        db.add(subtask)

    for rem in task_data.reminders:
        reminder = models.Reminder(task_id=task.id, remind_at=rem)
        db.add(reminder)

    db.commit()
    db.refresh(task)
    return task

@app.put("/api/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(task_id: int, task_data: schemas.TaskCreate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id, models.Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")

    task.title = task_data.title
    task.date = task_data.date
    task.time = task_data.time
    task.priority = task_data.priority
    task.status = task_data.status
    task.category = task_data.category
    task.location_name = task_data.location_name
    task.latitude = task_data.latitude
    task.longitude = task_data.longitude

    db.query(models.Subtask).filter(models.Subtask.task_id == task.id).delete()
    for sub in task_data.subtasks:
        db.add(models.Subtask(task_id=task.id, title=sub.title, is_done=sub.is_done))

    db.query(models.Reminder).filter(models.Reminder.task_id == task.id).delete()
    for rem in task_data.reminders:
        db.add(models.Reminder(task_id=task.id, remind_at=rem))

    db.commit()
    db.refresh(task)
    return task

@app.patch("/api/tasks/{task_id}/status", response_model=schemas.TaskResponse)
def update_task_status(task_id: int, status_update: schemas.TaskStatusUpdate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id, models.Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    task.status = status_update.status
    db.commit()
    db.refresh(task)
    return task

@app.patch("/api/tasks/{task_id}/subtasks/{subtask_id}", response_model=schemas.SubtaskResponse)
def update_subtask(
    task_id: int,
    subtask_id: int,
    subtask_update: schemas.SubtaskUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subtask = (
        db.query(models.Subtask)
        .join(models.Task)
        .filter(
            models.Subtask.id == subtask_id,
            models.Subtask.task_id == task_id,
            models.Task.user_id == current_user.id,
        )
        .first()
    )
    if not subtask:
        raise HTTPException(status_code=404, detail="Subtarefa não encontrada")

    subtask.is_done = subtask_update.is_done
    db.commit()
    db.refresh(subtask)
    return subtask

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id, models.Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    db.delete(task)
    db.commit()
    return {"message": "Tarefa excluída"}