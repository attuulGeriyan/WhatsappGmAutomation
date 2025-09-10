#!/usr/bin/env python3
"""
Test script to run only the FastAPI server without WhatsApp automation
"""
import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse, HTMLResponse
from datetime import datetime
import sys
sys.path.append('.')

from app.config import get_settings, setup_logging

# Setup logging
setup_logging()

# Create minimal FastAPI app for testing
app = FastAPI(
    title="WhatsApp Bot API Test",
    description="Simplified API server for testing",
    version="1.0.0"
)

@app.get("/")
async def health_check():
    """Simple health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "message": "FastAPI server is running"
    }

@app.get("/config")
async def get_config():
    """Get configuration"""
    try:
        settings = get_settings()
        return {
            "grandma_phone": settings.grandma_phone,
            "your_phone": settings.your_phone,
            "send_time": settings.send_time,
            "timezone": settings.timezone
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/test-dashboard", response_class=HTMLResponse)
async def test_dashboard():
    """Simple test dashboard"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>WhatsApp Bot Test Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .card { background: #f5f5f5; padding: 20px; margin: 20px 0; border-radius: 8px; }
            .success { color: green; }
            .info { color: blue; }
        </style>
    </head>
    <body>
        <h1>🤖 WhatsApp Bot Test Dashboard</h1>
        <div class="card">
            <h2 class="success">✅ FastAPI Server Working!</h2>
            <p class="info">The web server component is functioning correctly.</p>
            <p><strong>Next steps:</strong></p>
            <ul>
                <li>Test API endpoints: <a href="/config">/config</a></li>
                <li>Check health: <a href="/">/</a></li>
                <li>View docs: <a href="/docs">/docs</a></li>
            </ul>
        </div>
        <div class="card">
            <h3>Configuration Status</h3>
            <p>Phone numbers and settings are loaded from .env file</p>
            <button onclick="testConfig()">Test Config</button>
            <div id="config-result"></div>
        </div>
        
        <script>
            async function testConfig() {
                try {
                    const response = await fetch('/config');
                    const data = await response.json();
                    document.getElementById('config-result').innerHTML = 
                        '<pre>' + JSON.stringify(data, null, 2) + '</pre>';
                } catch (error) {
                    document.getElementById('config-result').innerHTML = 
                        '<p style="color: red;">Error: ' + error.message + '</p>';
                }
            }
        </script>
    </body>
    </html>
    """
    return html

if __name__ == "__main__":
    print("🚀 Starting FastAPI test server...")
    print("📊 Dashboard: http://localhost:8000/test-dashboard")
    print("📋 API Docs: http://localhost:8000/docs")
    print("❤️ Health Check: http://localhost:8000/")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )