from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, ForeignKey, Table
from sqlalchemy.orm import relationship, sessionmaker, declarative_base
from datetime import datetime

# Database setup (should match main.py)
SQLALCHEMY_DATABASE_URL = "sqlite:///./backend/app.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Define User and Role models (should match main.py)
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
    users = relationship("User", secondary=user_roles, back_populates="roles")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    roles = relationship("Role", secondary=user_roles, back_populates="users")

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def assign_admin_role(user_email: str):
    db = next(get_db())
    try:
        # Find the user
        user = db.query(User).filter(User.email == user_email).first()
        if not user:
            print(f"Error: User with email {user_email} not found.")
            return

        # Find or create the 'Admin' role
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        if not admin_role:
            admin_role = Role(name="admin", description="Administrator role")
            db.add(admin_role)
            db.commit()
            db.refresh(admin_role)
            print("Created 'admin' role.")

        # Assign the 'Admin' role to the user if not already assigned
        if admin_role not in user.roles:
            user.roles.append(admin_role)
            db.commit()
            print(f"Successfully assigned 'admin' role to {user_email}.")
        else:
            print(f"User {user_email} already has the 'admin' role.")

    except Exception as e:
        db.rollback()
        print(f"An error occurred: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    admin_email_to_assign = input("Enter the email of the user to assign 'admin' role (e.g., admin@example.com): ")
    if admin_email_to_assign:
        assign_admin_role(admin_email_to_assign)
    else:
        print("No email provided. Exiting.")

