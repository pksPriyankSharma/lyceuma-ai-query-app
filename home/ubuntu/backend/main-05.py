from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, ForeignKey, Table
from sqlalchemy.orm import relationship
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
import secrets
import os
import asyncio
import threading
from fastapi import UploadFile, File
from typing import List
from fastapi import Form
import aiofiles
import uuid
from pdf_processor import pdf_processor
from file_tracker import file_tracker, FileStatus

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Security setup
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")
security = HTTPBearer()

# FastAPI app
app = FastAPI(title="AI Query Application", version="1.0.0")

# File upload configuration - 50MB limit handled by FastAPI's default settings

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database Models
# Association table for many-to-many relationship between users and roles
user_roles = Table(
    'user_roles',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id'), primary_key=True)
)

class Role(Base):
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to users
    users = relationship("User", secondary=user_roles, back_populates="roles")

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to roles
    roles = relationship("Role", secondary=user_roles, back_populates="users")

class OTPCode(Base):
    __tablename__ = "otp_codes"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True, nullable=False)
    code = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class OTPVerify(BaseModel):
    email: EmailStr
    otp_code: str

class TextQuery(BaseModel):
    query: str

class Token(BaseModel):
    access_token: str
    token_type: str

class RoleResponse(BaseModel):
    id: int
    name: str
    description: str

class UserResponse(BaseModel):
    id: int
    email: str
    is_verified: bool
    roles: list[RoleResponse] = []

class UserManagement(BaseModel):
    email: EmailStr
    password: str
    roles: list[str] = []

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Utility functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def generate_otp():
    return str(secrets.randbelow(900000) + 100000)  # 6-digit OTP

# Authentication dependency
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

# Role-based access control
def require_role(required_role: str):
    def role_checker(current_user: User = Depends(get_current_user)):
        user_roles = [role.name for role in current_user.roles]
        if required_role not in user_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {required_role}"
            )
        return current_user
    return role_checker

# Helper function to get or create role
def get_or_create_role(db: Session, role_name: str, description: str = None):
    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        role = Role(name=role_name, description=description)
        db.add(role)
        db.commit()
        db.refresh(role)
    return role

# API Endpoints
@app.get("/")
async def root():
    return {"message": "AI Query Application API"}

@app.post("/auth/register", response_model=dict)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    # Password length validation for bcrypt
    if len(user.password.encode('utf-8')) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password cannot be longer than 72 characters due to hashing algorithm limitations."
        )

    # Check if user already exists
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(user.password)
    db_user = User(email=user.email, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Generate OTP
    otp_code = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=10)  # OTP expires in 10 minutes
    
    db_otp = OTPCode(email=user.email, code=otp_code, expires_at=expires_at)
    db.add(db_otp)
    db.commit()
    
    # Send OTP via email
    from email_service import email_service
    email_sent = email_service.send_otp_email(user.email, otp_code)
    
    if not email_sent:
        # If email fails, we should still allow the user to proceed for development
        # In production, you might want to handle this differently
        pass
    
    return {
        "message": "User registered successfully. OTP sent to email.",
        "otp_for_testing": otp_code  # Remove this in production
    }

@app.post("/auth/login", response_model=Token)
async def login(user: UserLogin, db: Session = Depends(get_db)):
    # Authenticate user
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    if not db_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email not verified. Please verify your email first."
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": db_user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/auth/verify-otp", response_model=dict)
async def verify_otp(otp_data: OTPVerify, db: Session = Depends(get_db)):
    # Find valid OTP
    db_otp = db.query(OTPCode).filter(
        OTPCode.email == otp_data.email,
        OTPCode.code == otp_data.otp_code,
        OTPCode.expires_at > datetime.utcnow(),
        OTPCode.is_used == False
    ).first()
    
    if not db_otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP"
        )
    
    # Mark OTP as used
    db_otp.is_used = True
    
    # Verify user
    db_user = db.query(User).filter(User.email == otp_data.email).first()
    if db_user:
        db_user.is_verified = True
    
    db.commit()
    
    # Send welcome email
    from email_service import email_service
    email_service.send_welcome_email(otp_data.email)
    
    return {"message": "Email verified successfully"}

@app.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    roles = [RoleResponse(id=role.id, name=role.name, description=role.description) for role in current_user.roles]
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        is_verified=current_user.is_verified,
        roles=roles
    )



@app.post("/admin/users", response_model=UserResponse, dependencies=[Depends(require_role("Admin"))])
async def create_user_by_admin(user_data: UserManagement, db: Session = Depends(get_db)):
    # Check if user already exists
    db_user = db.query(User).filter(User.email == user_data.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create new user
    hashed_password = get_password_hash(user_data.password)
    db_user = User(email=user_data.email, hashed_password=hashed_password, is_verified=True)
    
    # Assign roles
    for role_name in user_data.roles:
        role = get_or_create_role(db, role_name)
        db_user.roles.append(role)
        
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    roles = [RoleResponse(id=role.id, name=role.name, description=role.description) for role in db_user.roles]
    
    return UserResponse(
        id=db_user.id,
        email=db_user.email,
        is_verified=db_user.is_verified,
        roles=roles
    )

@app.get("/admin/users", response_model=List[UserResponse], dependencies=[Depends(require_role("Admin"))])
async def get_all_users(db: Session = Depends(get_db)):
    users = db.query(User).all()
    
    user_responses = []
    for user in users:
        roles = [RoleResponse(id=role.id, name=role.name, description=role.description) for role in user.roles]
        user_responses.append(
            UserResponse(
                id=user.id,
                email=user.email,
                is_verified=user.is_verified,
                roles=roles
            )
        )
    return user_responses

@app.put("/admin/users/{user_id}", response_model=UserResponse, dependencies=[Depends(require_role("Admin"))])
async def update_user_by_admin(user_id: int, user_data: UserManagement, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Update user details
    if user_data.email:
        db_user.email = user_data.email
    if user_data.password:
        db_user.hashed_password = get_password_hash(user_data.password)
        
    # Update roles
    if user_data.roles:
        # Clear existing roles
        db_user.roles.clear()
        # Add new roles
        for role_name in user_data.roles:
            role = get_or_create_role(db, role_name)
            db_user.roles.append(role)
            
    db.commit()
    db.refresh(db_user)
    
    roles = [RoleResponse(id=role.id, name=role.name, description=role.description) for role in db_user.roles]
    
    return UserResponse(
        id=db_user.id,
        email=db_user.email,
        is_verified=db_user.is_verified,
        roles=roles
    )

@app.delete("/admin/users/{user_id}", response_model=dict, dependencies=[Depends(require_role("Admin"))])
async def delete_user_by_admin(user_id: int, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
        
    db.delete(db_user)
    db.commit()
    
    return {"message": "User deleted successfully"}

@app.post("/upload/pdf", response_model=dict, dependencies=[Depends(require_role("Admin"))])
async def upload_pdf(files: List[UploadFile] = File(...), current_user: User = Depends(get_current_user)):
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files were uploaded."
        )

    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    file_ids = []
    for file in files:
        file_id = str(uuid.uuid4())
        file_path = os.path.join(upload_dir, f"{file_id}.pdf")
        
        try:
            async with aiofiles.open(file_path, "wb") as out_file:
                content = await file.read()
                await out_file.write(content)
            
            # ✅ Fixed indentation here
            file_tracker.add_file(
                filename=f"{file_id}.pdf",
                original_filename=file.filename,
                file_path=file_path,
                file_size=file.size,
                mime_type=file.content_type,
                uploaded_by=current_user.id
            )      

            # Start background processing
            thread = threading.Thread(target=pdf_processor.process_pdf, args=(file_path, file_id))
            thread.start()
            
            file_ids.append(file_id)

        except Exception as e:
            # Clean up if something goes wrong
            if os.path.exists(file_path):
                os.remove(file_path)
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error processing file {file.filename}: {str(e)}"
            )
            
    return {
        "message": "Files are being processed in the background.",
        "file_ids": file_ids
    }


@app.get("/upload/status/{file_id}", response_model=dict)
async def get_upload_status(file_id: str):
    try:
        status_info = file_tracker.get_status(file_id)
        if not status_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File ID not found."
            )
        return status_info
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving status: {str(e)}"
        )

@app.get("/upload/logs", response_model=dict, dependencies=[Depends(require_role("Admin"))])
async def get_all_file_logs(db: Session = Depends(get_db)):
    try:
        logs = file_tracker.get_all_logs()
        return {
            "logs": logs
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving file logs: {str(e)}"
        )

# Enhanced query endpoint with vector search
@app.post("/query/submit", response_model=dict)
async def submit_query(query: str = Form(...), attachments: List[UploadFile] = File([]), current_user: User = Depends(get_current_user)): # Check if user has Student or Admin role
    user_roles = [role.name for role in current_user.roles]
    if "Student" not in user_roles and "Admin" not in user_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Only Students and Admins can submit queries."
        )
    
    try:
        # Perform semantic search using the PDF processor
        top_k = 3  # Retrieve top 3 matches
        # Process attachments if any
        if attachments:
            for uploaded_file in attachments:
                file_name = uploaded_file.filename
                file_content = await uploaded_file.read()
                # Assuming pdf_processor can handle bytes content directly
                pdf_processor.process_pdf_file(file_content, file_name)
                file_tracker.add_file(file_name, current_user.email, FileStatus.PROCESSED)

        # Perform semantic search using the PDF processor
        top_k = 3  # Retrieve top 3 matches
        search_results = pdf_processor.search_similar(query, top_k=top_k)
        
        return {
            "message": "Query processed successfully",
            "results": search_results
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )

@app.on_event("startup")
async def startup_event():
    # Create roles if they don't exist
    db = SessionLocal()
    get_or_create_role(db, "Admin", "Administrator with full access")
    get_or_create_role(db, "Student", "Student with limited access")
    db.close()

# This is for running the app with `python main.py`
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)




