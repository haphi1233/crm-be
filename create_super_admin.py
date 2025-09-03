"""
Script to create a super admin user for the 3-tier authorization system.
"""
import sys
import os
from datetime import datetime

# Add the app directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from sqlalchemy.orm import sessionmaker
from app.core.database import engine
from app.models.user_model import User
from app.core.auth_utils import get_password_hash
from app.common.enums.roles import Role

# Create database session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def create_super_admin():
    """Create a super admin user if it doesn't exist."""
    db = SessionLocal()
    
    try:
        # Check if super admin already exists
        existing_super_admin = db.query(User).filter(User.role == Role.SUPER_ADMIN.value).first()
        
        if existing_super_admin:
            print(f"Super admin already exists: {existing_super_admin.email}")
            return existing_super_admin
        
        # Create super admin user
        super_admin_data = {
            "full_name": "Super Administrator",
            "email": "superadmin@example.com",
            "hashed_password": get_password_hash("superadmin123456"),
            "role": Role.SUPER_ADMIN.value,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        super_admin = User(**super_admin_data)
        db.add(super_admin)
        db.commit()
        db.refresh(super_admin)
        
        print(f"✅ Super admin created successfully!")
        print(f"Email: {super_admin.email}")
        print(f"Password: superadmin123456")
        print(f"Role: {super_admin.role}")
        
        return super_admin
        
    except Exception as e:
        print(f"❌ Error creating super admin: {str(e)}")
        db.rollback()
        return None
    finally:
        db.close()

def create_test_admin():
    """Create a test admin user."""
    db = SessionLocal()
    
    try:
        # Check if test admin already exists
        existing_admin = db.query(User).filter(User.email == "admin@example.com").first()
        
        if existing_admin:
            print(f"Test admin already exists: {existing_admin.email}")
            return existing_admin
        
        # Create test admin user
        admin_data = {
            "full_name": "Test Administrator",
            "email": "admin@example.com", 
            "hashed_password": get_password_hash("admin123456"),
            "role": Role.ADMIN.value,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        admin = User(**admin_data)
        db.add(admin)
        db.commit()
        db.refresh(admin)
        
        print(f"✅ Test admin created successfully!")
        print(f"Email: {admin.email}")
        print(f"Password: admin123456")
        print(f"Role: {admin.role}")
        
        return admin
        
    except Exception as e:
        print(f"❌ Error creating test admin: {str(e)}")
        db.rollback()
        return None
    finally:
        db.close()

def create_test_user():
    """Create a test regular user."""
    db = SessionLocal()
    
    try:
        # Check if test user already exists
        existing_user = db.query(User).filter(User.email == "user@example.com").first()
        
        if existing_user:
            print(f"Test user already exists: {existing_user.email}")
            return existing_user
        
        # Create test user
        user_data = {
            "full_name": "Test User",
            "email": "user@example.com",
            "hashed_password": get_password_hash("user123456"),
            "role": Role.USER.value,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        user = User(**user_data)
        db.add(user)
        db.commit()
        db.refresh(user)
        
        print(f"✅ Test user created successfully!")
        print(f"Email: {user.email}")
        print(f"Password: user123456")
        print(f"Role: {user.role}")
        
        return user
        
    except Exception as e:
        print(f"❌ Error creating test user: {str(e)}")
        db.rollback()
        return None
    finally:
        db.close()

if __name__ == "__main__":
    print("🚀 Setting up 3-tier authorization system users...")
    print("=" * 50)
    
    # Create users for each role
    super_admin = create_super_admin()
    admin = create_test_admin()
    user = create_test_user()
    
    print("\n" + "=" * 50)
    print("📋 Summary:")
    print("SUPER_ADMIN: superadmin@example.com / superadmin123456")
    print("ADMIN: admin@example.com / admin123456") 
    print("USER: user@example.com / user123456")
    print("\n🎯 3-tier authorization system is ready!")
    print("\nRole Hierarchy:")
    print("1. SUPER_ADMIN - Full system access")
    print("2. ADMIN - User management access")
    print("3. USER - Self management only")
