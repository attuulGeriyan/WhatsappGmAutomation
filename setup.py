#!/usr/bin/env python3
"""
Setup script for WhatsApp Good Morning Bot
Handles environment setup and first-time configuration
"""
import os
import shutil
from pathlib import Path

def setup_environment():
    """Setup environment file from template"""
    env_template = Path(".env.template")
    env_file = Path(".env")
    
    if not env_file.exists() and env_template.exists():
        print("📝 Creating .env file from template...")
        shutil.copy(env_template, env_file)
        
        print("✅ Environment file created!")
        print("📋 Please edit .env file with your phone numbers and settings:")
        print(f"   - GRANDMA_PHONE: Your grandma's phone number (with country code)")
        print(f"   - YOUR_PHONE: Your phone number for notifications")
        print(f"   - SEND_TIME: Time to send daily messages (default: 07:00)")
        print(f"   - TIMEZONE: Your timezone (default: Asia/Kolkata)")
        print()
        return False
    elif env_file.exists():
        print("✅ Environment file already exists")
        return True
    else:
        print("❌ No .env.template file found")
        return False

def create_directories():
    """Create necessary directories"""
    directories = [
        "sessions",
        "cache", 
        "cache/images",
        "logs"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    print("✅ Created necessary directories")

def check_dependencies():
    """Check if all dependencies are installed"""
    try:
        import fastapi, uvicorn, selenium, apscheduler, PIL, requests
        print("✅ All dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Run: pip install -r requirements.txt")
        return False

def main():
    """Main setup function"""
    print("🚀 WhatsApp Good Morning Bot Setup")
    print("=" * 40)
    
    # Create directories
    create_directories()
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Setup environment
    env_ready = setup_environment()
    
    print("\n📋 Setup Summary:")
    print("✅ Directories created")
    print("✅ Dependencies checked")
    
    if env_ready:
        print("✅ Environment configured")
        print("\n🎯 Next steps:")
        print("1. Run: python -m app.main")
        print("2. Scan QR code in browser when prompted")
        print("3. Visit http://localhost:8000/dashboard to monitor")
    else:
        print("⏳ Environment needs configuration")
        print("\n🎯 Next steps:")
        print("1. Edit the .env file with your phone numbers")
        print("2. Run: python -m app.main")
        print("3. Scan QR code in browser when prompted")
    
    print("\n📚 Documentation:")
    print("- Dashboard: http://localhost:8000/dashboard")
    print("- API docs: http://localhost:8000/docs")
    print("- Health: http://localhost:8000/")

if __name__ == "__main__":
    main()