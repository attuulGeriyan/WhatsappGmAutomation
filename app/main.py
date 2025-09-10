"""
FastAPI main application for WhatsApp Good Morning Bot
Provides REST API endpoints for monitoring, testing, and control
"""
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel
import uvicorn

from .config import get_settings, setup_logging, validate_environment
from .scheduler import get_scheduler, WhatsAppBotScheduler

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Pydantic models for API
class StatusResponse(BaseModel):
    """API response for status endpoint"""
    status: str
    timestamp: str
    scheduler_running: bool
    whatsapp_connected: bool
    message_monitoring: bool
    today_stats: Optional[Dict[str, Any]] = None
    next_scheduled: Optional[Dict[str, str]] = None

class TestResponse(BaseModel):
    """API response for test endpoints"""
    success: bool
    message: str
    timestamp: str

class StatsResponse(BaseModel):
    """API response for statistics"""
    daily_stats: Dict[str, Any]
    job_history: List[Dict[str, Any]]
    summary: Dict[str, Any]

class HealthResponse(BaseModel):
    """API response for health check"""
    status: str
    version: str
    uptime: str
    environment: str

# Global variables
app_start_time = datetime.now()
scheduler_instance: Optional[WhatsAppBotScheduler] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global scheduler_instance
    
    logger.info("🚀 Starting WhatsApp Good Morning Bot...")
    
    try:
        # Validate environment
        validate_environment()
        
        # Always start the FastAPI server, but initialize scheduler in background
        logger.info("✅ FastAPI server starting...")
        
        # Try to initialize scheduler, but don't fail if WhatsApp connection fails
        try:
            scheduler_instance = get_scheduler()
            
            if await scheduler_instance.initialize():
                if await scheduler_instance.start():
                    logger.info("✅ WhatsApp scheduler started successfully")
                else:
                    logger.warning("⚠️ Failed to start WhatsApp scheduler, but API server will continue")
            else:
                logger.warning("⚠️ Failed to initialize WhatsApp scheduler, but API server will continue")
                
        except Exception as scheduler_error:
            logger.warning(f"⚠️ Scheduler initialization failed: {scheduler_error}")
            logger.info("🌐 FastAPI server will continue without WhatsApp automation")
            scheduler_instance = None
        
        logger.info("✅ Application started (API server ready)")
        yield
        
    except Exception as e:
        logger.error(f"❌ Critical application startup failed: {e}")
        # Still try to start API server for debugging
        logger.info("🌐 Starting API server in debug mode...")
        yield
    finally:
        # Cleanup
        logger.info("🛑 Shutting down WhatsApp Good Morning Bot...")
        if scheduler_instance:
            try:
                await scheduler_instance.cleanup()
            except Exception as e:
                logger.warning(f"Error during scheduler cleanup: {e}")
        logger.info("✅ Application shutdown complete")

# Create FastAPI app
settings = get_settings()
app = FastAPI(
    title="WhatsApp Good Morning Bot",
    description="AI-powered WhatsApp bot that sends daily good morning images with inspirational quotes",
    version="1.0.0",
    lifespan=lifespan
)

# Dependency to get scheduler
async def get_scheduler_dependency() -> Optional[WhatsAppBotScheduler]:
    """Dependency to get scheduler instance"""
    return scheduler_instance  # Can be None if WhatsApp failed to initialize

# Health check endpoint
@app.get("/", response_model=HealthResponse, summary="Health Check")
async def health_check():
    """Health check endpoint"""
    try:
        uptime = datetime.now() - app_start_time
        uptime_str = f"{uptime.days}d {uptime.seconds//3600}h {(uptime.seconds//60)%60}m"
        
        return HealthResponse(
            status="healthy" if scheduler_instance and scheduler_instance.is_running else "unhealthy",
            version="1.0.0",
            uptime=uptime_str,
            environment=settings.environment
        )
    except Exception as e:
        logger.error(f"Health check error: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")

@app.get("/status", response_model=StatusResponse, summary="Get Bot Status")
async def get_status(scheduler: Optional[WhatsAppBotScheduler] = Depends(get_scheduler_dependency)):
    """Get comprehensive bot status"""
    try:
        if not scheduler:
            # Scheduler not initialized
            return StatusResponse(
                status="api_only",
                timestamp=datetime.now().isoformat(),
                scheduler_running=False,
                whatsapp_connected=False,
                message_monitoring=False,
                today_stats={"note": "WhatsApp automation not initialized"},
                next_scheduled=None
            )
        
        status = scheduler.get_status()
        
        return StatusResponse(
            status="running" if status.get("is_running") else "stopped",
            timestamp=datetime.now().isoformat(),
            scheduler_running=status.get("scheduler_running", False),
            whatsapp_connected=status.get("whatsapp_connected", False),
            message_monitoring=status.get("message_monitoring", False),
            today_stats=status.get("today_stats"),
            next_scheduled=status.get("next_run_times")
        )
        
    except Exception as e:
        logger.error(f"Status endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get status: {e}")

@app.post("/send-test", response_model=TestResponse, summary="Send Test Good Morning")
async def send_test_message(
    background_tasks: BackgroundTasks,
    scheduler: Optional[WhatsAppBotScheduler] = Depends(get_scheduler_dependency)
):
    """Manually trigger a test good morning message"""
    try:
        if not scheduler:
            return TestResponse(
                success=False,
                message="WhatsApp automation not available. Check /status for details.",
                timestamp=datetime.now().isoformat()
            )
        
        logger.info("Manual test message triggered via API")
        
        # Add background task to send message
        background_tasks.add_task(scheduler.send_test_message)
        
        return TestResponse(
            success=True,
            message="Test good morning message queued for sending",
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Test message endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to queue test message: {e}")

@app.post("/send-message", response_model=TestResponse, summary="Send Custom Message")
async def send_custom_message(
    message: str,
    background_tasks: BackgroundTasks,
    scheduler: Optional[WhatsAppBotScheduler] = Depends(get_scheduler_dependency)
):
    """Send a custom text message to grandma"""
    try:
        if not scheduler:
            return TestResponse(
                success=False,
                message="WhatsApp automation not available. Check /status for details.",
                timestamp=datetime.now().isoformat()
            )
        
        if not scheduler.whatsapp_client:
            return TestResponse(
                success=False,
                message="WhatsApp client not available.",
                timestamp=datetime.now().isoformat()
            )
        
        logger.info(f"Custom message triggered via API: '{message}'")
        
        # Add background task to send custom message
        async def send_message_task():
            try:
                settings = get_settings()
                success = await scheduler.whatsapp_client.send_message_to_contact(
                    settings.grandma_phone,
                    message
                )
                if success:
                    logger.info(f"✅ Custom message sent successfully: '{message}'")
                else:
                    logger.error(f"❌ Failed to send custom message: '{message}'")
            except Exception as e:
                logger.error(f"Error sending custom message: {e}")
        
        background_tasks.add_task(send_message_task)
        
        return TestResponse(
            success=True,
            message=f"Custom message '{message}' queued for sending to grandma",
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Custom message endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to queue custom message: {e}")

@app.post("/cleanup", response_model=TestResponse, summary="Trigger Cleanup")
async def trigger_cleanup(
    background_tasks: BackgroundTasks,
    scheduler: Optional[WhatsAppBotScheduler] = Depends(get_scheduler_dependency)
):
    """Manually trigger cleanup tasks"""
    try:
        if not scheduler:
            return TestResponse(
                success=False,
                message="WhatsApp automation not available. Check /status for details.",
                timestamp=datetime.now().isoformat()
            )
        
        logger.info("Manual cleanup triggered via API")
        
        # Add background task for cleanup
        background_tasks.add_task(scheduler.trigger_cleanup)
        
        return TestResponse(
            success=True,
            message="Cleanup tasks queued",
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Cleanup endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to queue cleanup: {e}")

@app.get("/stats", response_model=StatsResponse, summary="Get Statistics")
async def get_statistics(
    days: int = 7,
    scheduler: Optional[WhatsAppBotScheduler] = Depends(get_scheduler_dependency)
):
    """Get bot statistics and history"""
    try:
        if days < 1 or days > 30:
            raise HTTPException(status_code=400, detail="Days must be between 1 and 30")
        
        if not scheduler:
            # Return empty stats if scheduler not available
            return StatsResponse(
                daily_stats={"note": "WhatsApp automation not initialized"},
                job_history=[],
                summary={
                    "days_requested": days,
                    "today": {"note": "Statistics not available"},
                    "period_totals": {"note": "WhatsApp automation not initialized"}
                }
            )
        
        # Get statistics
        if scheduler.message_monitor:
            daily_stats = scheduler.message_monitor.get_stats_summary(days=days)
            today_stats = scheduler.message_monitor.get_today_stats()
        else:
            daily_stats = {}
            today_stats = None
        
        # Get job history
        job_history = scheduler.get_job_history(days=days)
        
        # Create summary
        summary = {
            "days_requested": days,
            "today": {
                "total_images": today_stats.total_images_sent if today_stats else 0,
                "scheduled_images": today_stats.scheduled_images_sent if today_stats else 0,
                "additional_images": today_stats.additional_images_sent if today_stats else 0,
                "requests": today_stats.another_one_requests if today_stats else 0
            },
            "period_totals": daily_stats
        }
        
        return StatsResponse(
            daily_stats=daily_stats,
            job_history=job_history,
            summary=summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Stats endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {e}")

@app.get("/logs", summary="Get Recent Logs")
async def get_logs(lines: int = 50):
    """Get recent log entries"""
    try:
        if lines < 1 or lines > 1000:
            raise HTTPException(status_code=400, detail="Lines must be between 1 and 1000")
        
        log_file = settings.log_dir / "whatsapp_bot.log"
        
        if not log_file.exists():
            return {"logs": [], "message": "No log file found"}
        
        # Read last N lines from log file
        with open(log_file, 'r') as f:
            all_lines = f.readlines()
            recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
        
        return {
            "logs": [line.strip() for line in recent_lines],
            "total_lines": len(recent_lines),
            "requested_lines": lines
        }
        
    except Exception as e:
        logger.error(f"Logs endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get logs: {e}")

@app.get("/config", summary="Get Configuration (Safe)")
async def get_config():
    """Get safe configuration information (no secrets)"""
    try:
        safe_config = {
            "send_time": settings.send_time,
            "timezone": settings.timezone,
            "max_additional_images": settings.max_additional_images,
            "response_delay": settings.response_delay,
            "environment": settings.environment,
            "debug": settings.debug,
            "test_mode": settings.test_mode,
            "headless": settings.headless
        }
        
        return safe_config
        
    except Exception as e:
        logger.error(f"Config endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get config: {e}")

@app.get("/dashboard", response_class=HTMLResponse, summary="Simple Dashboard")
async def dashboard():
    """Simple HTML dashboard for monitoring"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>WhatsApp Good Morning Bot Dashboard</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; }
            .card { background: white; padding: 20px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            .header { text-align: center; color: #25D366; margin-bottom: 30px; }
            .status { display: flex; justify-content: space-between; flex-wrap: wrap; }
            .status-item { background: #e8f5e8; padding: 15px; margin: 5px; border-radius: 5px; min-width: 200px; }
            .status-item.error { background: #ffe8e8; }
            .status-item.warning { background: #fff3cd; }
            .button { background: #25D366; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; margin: 5px; }
            .button:hover { background: #128C7E; }
            .logs { background: #f8f9fa; padding: 15px; border-radius: 5px; font-family: monospace; font-size: 12px; max-height: 300px; overflow-y: auto; }
            .refresh-info { text-align: center; color: #666; margin: 20px 0; }
        </style>
        <script>
            async function refreshData() {
                try {
                    const response = await fetch('/status');
                    const data = await response.json();
                    updateStatus(data);
                } catch (error) {
                    console.error('Error fetching status:', error);
                }
            }
            
            function updateStatus(data) {
                document.getElementById('status-text').textContent = data.status;
                document.getElementById('whatsapp-status').textContent = data.whatsapp_connected ? 'Connected' : 'Disconnected';
                document.getElementById('monitoring-status').textContent = data.message_monitoring ? 'Active' : 'Inactive';
                document.getElementById('last-update').textContent = new Date().toLocaleTimeString();
                
                if (data.today_stats) {
                    document.getElementById('images-sent').textContent = data.today_stats.total_images_sent || 0;
                    document.getElementById('additional-sent').textContent = data.today_stats.additional_images_sent || 0;
                    document.getElementById('requests-count').textContent = data.today_stats.another_one_requests || 0;
                }
            }
            
            async function sendTest() {
                try {
                    const response = await fetch('/send-test', { method: 'POST' });
                    const data = await response.json();
                    alert(data.message);
                } catch (error) {
                    alert('Error sending test message');
                }
            }
            
            // Auto-refresh every 30 seconds
            setInterval(refreshData, 30000);
            
            // Initial load
            document.addEventListener('DOMContentLoaded', refreshData);
        </script>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🌅 WhatsApp Good Morning Bot</h1>
                <p>AI-powered daily inspiration for grandma ❤️</p>
            </div>
            
            <div class="card">
                <h2>System Status</h2>
                <div class="status">
                    <div class="status-item">
                        <strong>Bot Status:</strong> <span id="status-text">Loading...</span>
                    </div>
                    <div class="status-item">
                        <strong>WhatsApp:</strong> <span id="whatsapp-status">Loading...</span>
                    </div>
                    <div class="status-item">
                        <strong>Monitoring:</strong> <span id="monitoring-status">Loading...</span>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>Today's Activity</h2>
                <div class="status">
                    <div class="status-item">
                        <strong>Images Sent:</strong> <span id="images-sent">0</span>
                    </div>
                    <div class="status-item">
                        <strong>Additional Images:</strong> <span id="additional-sent">0</span>
                    </div>
                    <div class="status-item">
                        <strong>"Another One" Requests:</strong> <span id="requests-count">0</span>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>Actions</h2>
                <button class="button" onclick="sendTest()">Send Test Message</button>
                <button class="button" onclick="window.open('/stats', '_blank')">View Statistics</button>
                <button class="button" onclick="window.open('/logs', '_blank')">View Logs</button>
                <button class="button" onclick="refreshData()">Refresh Status</button>
            </div>
            
            <div class="refresh-info">
                Last updated: <span id="last-update">Never</span> | Auto-refresh every 30 seconds
            </div>
        </div>
    </body>
    </html>
    """
    return html_content

# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": str(type(exc).__name__)}
    )

# Development server
def run_dev_server():
    """Run development server"""
    try:
        logger.info("Starting development server...")
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=settings.port,
            reload=True,
            log_level="info" if settings.debug else "warning"
        )
    except Exception as e:
        logger.error(f"Failed to start development server: {e}")

if __name__ == "__main__":
    run_dev_server()