"""
Scheduler for WhatsApp Good Morning Bot
Handles daily scheduling, message monitoring, and maintenance tasks
"""
import asyncio
import logging
from datetime import datetime, time, timedelta
from typing import Optional, Dict, Any, Callable, List
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.executors.asyncio import AsyncIOExecutor
from apscheduler.jobstores.memory import MemoryJobStore
import pytz

from .config import get_settings
from .whatsapp_client import WhatsAppClient
from .image_service import ImageService
from .message_monitor import MessageMonitor

logger = logging.getLogger(__name__)

class WhatsAppBotScheduler:
    """Main scheduler for the WhatsApp Good Morning Bot"""
    
    def __init__(self):
        self.settings = get_settings()
        self.scheduler: Optional[AsyncIOScheduler] = None
        self.whatsapp_client: Optional[WhatsAppClient] = None
        self.image_service: Optional[ImageService] = None
        self.message_monitor: Optional[MessageMonitor] = None
        
        self.is_running = False
        self.last_status = "Not started"
        self.job_status: Dict[str, Any] = {}
        self.job_locks: Dict[str, bool] = {}  # Prevent simultaneous job execution
        
    async def initialize(self):
        """Initialize all components"""
        try:
            logger.info("Initializing WhatsApp Bot Scheduler...")
            
            # Initialize services
            self.whatsapp_client = WhatsAppClient()
            self.image_service = ImageService()
            
            # Initialize WhatsApp client
            if not await self.whatsapp_client.initialize():
                raise Exception("Failed to initialize WhatsApp client")
            
            # Initialize message monitor
            self.message_monitor = MessageMonitor(
                self.whatsapp_client,
                self.image_service
            )
            
            # Setup scheduler
            timezone = pytz.timezone(self.settings.timezone)
            
            jobstores = {
                'default': MemoryJobStore()
            }
            
            executors = {
                'default': AsyncIOExecutor()
            }
            
            job_defaults = {
                'coalesce': False,
                'max_instances': 1,
                'misfire_grace_time': 300  # 5 minutes
            }
            
            self.scheduler = AsyncIOScheduler(
                jobstores=jobstores,
                executors=executors,
                job_defaults=job_defaults,
                timezone=timezone
            )
            
            # Schedule jobs
            await self._schedule_jobs()
            
            logger.info("WhatsApp Bot Scheduler initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize scheduler: {e}")
            await self.cleanup()
            return False
    
    async def _schedule_jobs(self):
        """Schedule all recurring jobs"""
        try:
            # Parse send time
            send_time_parts = self.settings.send_time.split(":")
            send_hour = int(send_time_parts[0])
            send_minute = int(send_time_parts[1])
            
            # Production mode: send daily at specified time (7:00 AM)
            logger.info(f"Scheduling daily good morning at {self.settings.send_time} ({self.settings.timezone})")
            self.scheduler.add_job(
                self._send_daily_good_morning,
                trigger=CronTrigger(hour=send_hour, minute=send_minute),
                id='daily_good_morning',
                name='Daily Good Morning Message',
                replace_existing=True
            )
            
            # Schedule daily cleanup at 2 AM
            self.scheduler.add_job(
                self._daily_cleanup,
                trigger=CronTrigger(hour=2, minute=0),
                id='daily_cleanup',
                name='Daily Cleanup Tasks',
                replace_existing=True
            )
            
            # Schedule status check every 30 minutes
            self.scheduler.add_job(
                self._status_check,
                trigger=IntervalTrigger(minutes=30),
                id='status_check',
                name='System Status Check',
                replace_existing=True
            )
            
            # Schedule weekly stats report (Sunday at 9 PM)
            self.scheduler.add_job(
                self._weekly_stats_report,
                trigger=CronTrigger(day_of_week='sun', hour=21, minute=0),
                id='weekly_stats',
                name='Weekly Statistics Report',
                replace_existing=True
            )
            
            logger.info(f"Scheduled {len(self.scheduler.get_jobs())} jobs")
            
        except Exception as e:
            logger.error(f"Error scheduling jobs: {e}")
            raise
    
    async def start(self):
        """Start the scheduler and all services"""
        try:
            if self.is_running:
                logger.info("Scheduler is already running")
                return True
            
            logger.info("Starting WhatsApp Bot Scheduler...")
            
            # Start scheduler
            if self.scheduler:
                self.scheduler.start()
                logger.info("APScheduler started")
            
            # Start message monitoring
            if self.message_monitor:
                await self.message_monitor.start_monitoring()
                logger.info("Message monitoring started")
            
            self.is_running = True
            self.last_status = "Running"
            
            # Send startup notification
            if self.whatsapp_client:
                await self.whatsapp_client.notify_status(
                    self.settings.your_phone,
                    f"🚀 Bot started successfully at {datetime.now().strftime('%H:%M')}"
                )
            
            logger.info("✅ WhatsApp Bot Scheduler started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start scheduler: {e}")
            self.is_running = False
            self.last_status = f"Start failed: {e}"
            return False
    
    async def stop(self):
        """Stop the scheduler and all services"""
        try:
            logger.info("Stopping WhatsApp Bot Scheduler...")
            
            # Stop message monitoring
            if self.message_monitor:
                self.message_monitor.stop_monitoring()
                logger.info("Message monitoring stopped")
            
            # Stop scheduler
            if self.scheduler and self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                logger.info("APScheduler stopped")
            
            self.is_running = False
            self.last_status = "Stopped"
            
            logger.info("WhatsApp Bot Scheduler stopped")
            
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")
            self.last_status = f"Stop error: {e}"
    
    async def cleanup(self):
        """Cleanup all resources"""
        try:
            await self.stop()
            
            if self.whatsapp_client:
                await self.whatsapp_client.cleanup()
            
            logger.info("Scheduler cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    # Scheduled job functions
    async def _send_daily_good_morning(self):
        """Send daily good morning image to grandma"""
        job_id = "daily_good_morning"
        
        # Check if job is already running
        if self.job_locks.get(job_id, False):
            logger.warning(f"Job {job_id} is already running, skipping...")
            return
        
        try:
            # Lock the job
            self.job_locks[job_id] = True
            logger.info("🌅 Starting daily good morning job...")
            self.job_status[job_id] = {"status": "running", "started": datetime.now()}
            
            # Check if WhatsApp is connected
            if not self.whatsapp_client.is_connected():
                logger.error("WhatsApp client not connected")
                await self._handle_job_error(job_id, "WhatsApp client not connected")
                return
            
            # Generate today's image
            today = datetime.now().date().isoformat()
            image_data = await self.image_service.generate_daily_image(today)
            
            if not image_data:
                logger.error("Failed to generate daily image")
                await self._handle_job_error(job_id, "Failed to generate image")
                return
            
            # Send image to grandma
            success = await self.whatsapp_client.send_image_to_contact(
                self.settings.grandma_phone,
                image_data,
                caption="Good morning dear! Hope you have a wonderful day! ❤️"
            )
            
            if success:
                # Update stats
                if self.message_monitor:
                    stats = self.message_monitor.get_today_stats()
                    stats.scheduled_images_sent += 1
                    stats.total_images_sent += 1
                    self.message_monitor._save_daily_stats()
                
                # Send success notification
                await self.whatsapp_client.notify_status(
                    self.settings.your_phone,
                    f"✅ Daily good morning sent to grandma at {datetime.now().strftime('%H:%M')}"
                )
                
                self.job_status[job_id] = {
                    "status": "completed",
                    "completed": datetime.now(),
                    "result": "success"
                }
                
                logger.info("✅ Daily good morning sent successfully")
            else:
                await self._handle_job_error(job_id, "Failed to send image")
                
        except Exception as e:
            logger.error(f"Error in daily good morning job: {e}")
            await self._handle_job_error(job_id, str(e))
        finally:
            # Always unlock the job
            self.job_locks[job_id] = False
    
    async def _daily_cleanup(self):
        """Perform daily cleanup tasks"""
        job_id = "daily_cleanup"
        try:
            logger.info("🧹 Starting daily cleanup...")
            self.job_status[job_id] = {"status": "running", "started": datetime.now()}
            
            # Clean up old cached images
            if self.image_service:
                self.image_service.cleanup_old_cache(days_to_keep=7)
            
            # Clean up old statistics
            if self.message_monitor:
                self.message_monitor.cleanup_old_stats(days_to_keep=30)
            
            # Clean up old logs (keep last 14 days)
            await self._cleanup_old_logs(days_to_keep=14)
            
            self.job_status[job_id] = {
                "status": "completed",
                "completed": datetime.now(),
                "result": "success"
            }
            
            logger.info("✅ Daily cleanup completed")
            
        except Exception as e:
            logger.error(f"Error in daily cleanup: {e}")
            await self._handle_job_error(job_id, str(e))
    
    async def _status_check(self):
        """Check system status and reconnect if needed"""
        job_id = "status_check"
        try:
            self.job_status[job_id] = {"status": "running", "started": datetime.now()}
            
            issues = []
            
            # Check WhatsApp connection
            if not self.whatsapp_client.is_connected():
                logger.warning("WhatsApp connection lost, attempting reconnect...")
                if not await self.whatsapp_client.initialize():
                    issues.append("WhatsApp connection failed")
            
            # Check message monitoring
            if self.message_monitor and not self.message_monitor.monitoring:
                logger.warning("Message monitoring not running, restarting...")
                try:
                    await self.message_monitor.start_monitoring()
                except Exception as e:
                    issues.append(f"Message monitoring restart failed: {e}")
            
            # Report issues if any
            if issues:
                error_msg = "System issues detected: " + "; ".join(issues)
                await self.whatsapp_client.notify_status(
                    self.settings.your_phone,
                    f"⚠️ {error_msg}"
                )
                await self._handle_job_error(job_id, error_msg)
            else:
                self.job_status[job_id] = {
                    "status": "completed",
                    "completed": datetime.now(),
                    "result": "all_good"
                }
                logger.debug("Status check: All systems operational")
                
        except Exception as e:
            logger.error(f"Error in status check: {e}")
            await self._handle_job_error(job_id, str(e))
    
    async def _weekly_stats_report(self):
        """Send weekly statistics report"""
        job_id = "weekly_stats"
        try:
            logger.info("📊 Generating weekly stats report...")
            self.job_status[job_id] = {"status": "running", "started": datetime.now()}
            
            if not self.message_monitor:
                return
            
            stats = self.message_monitor.get_stats_summary(days=7)
            
            if stats["total_days"] > 0:
                report = f"""📊 Weekly Bot Report:
                
🎯 Images sent: {stats['total_images_sent']}
➕ Additional images: {stats['total_additional_images']} 
🔄 "Another one" requests: {stats['total_another_one_requests']}
📅 Active days: {stats['total_days']}/7

Keep spreading joy! ❤️"""
                
                await self.whatsapp_client.send_message_to_contact(
                    self.settings.your_phone,
                    report
                )
            
            self.job_status[job_id] = {
                "status": "completed", 
                "completed": datetime.now(),
                "result": "report_sent"
            }
            
            logger.info("Weekly stats report sent")
            
        except Exception as e:
            logger.error(f"Error generating weekly stats: {e}")
            await self._handle_job_error(job_id, str(e))
    
    async def _handle_job_error(self, job_id: str, error_msg: str):
        """Handle job errors and notifications"""
        try:
            self.job_status[job_id] = {
                "status": "failed",
                "failed": datetime.now(),
                "error": error_msg
            }
            
            # Send error notification
            if self.whatsapp_client:
                await self.whatsapp_client.notify_status(
                    self.settings.your_phone,
                    f"❌ Job '{job_id}' failed: {error_msg}"
                )
                
        except Exception as e:
            logger.error(f"Error handling job error: {e}")
    
    async def _cleanup_old_logs(self, days_to_keep: int):
        """Clean up old log files"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            if self.settings.log_dir.exists():
                for log_file in self.settings.log_dir.glob("*.log*"):
                    try:
                        file_time = datetime.fromtimestamp(log_file.stat().st_mtime)
                        if file_time < cutoff_date:
                            log_file.unlink()
                            logger.debug(f"Removed old log file: {log_file.name}")
                    except Exception as e:
                        logger.warning(f"Error removing log file {log_file}: {e}")
                        
        except Exception as e:
            logger.warning(f"Error cleaning up logs: {e}")
    
    # Manual trigger methods
    async def send_test_message(self) -> bool:
        """Manually trigger a test good morning message"""
        try:
            logger.info("Sending test good morning message...")
            return await self._send_daily_good_morning()
        except Exception as e:
            logger.error(f"Test message failed: {e}")
            return False
    
    async def trigger_cleanup(self) -> bool:
        """Manually trigger cleanup tasks"""
        try:
            logger.info("Manually triggering cleanup...")
            await self._daily_cleanup()
            return True
        except Exception as e:
            logger.error(f"Manual cleanup failed: {e}")
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """Get current scheduler status"""
        try:
            status = {
                "is_running": self.is_running,
                "last_status": self.last_status,
                "scheduler_running": self.scheduler.running if self.scheduler else False,
                "whatsapp_connected": self.whatsapp_client.is_connected() if self.whatsapp_client else False,
                "message_monitoring": self.message_monitor.monitoring if self.message_monitor else False,
                "scheduled_jobs": [],
                "job_status": self.job_status,
                "next_run_times": {}
            }
            
            if self.scheduler:
                for job in self.scheduler.get_jobs():
                    status["scheduled_jobs"].append({
                        "id": job.id,
                        "name": job.name,
                        "next_run": job.next_run_time.isoformat() if job.next_run_time else None
                    })
                    
                    if job.next_run_time:
                        status["next_run_times"][job.id] = job.next_run_time.isoformat()
            
            # Get today's stats
            if self.message_monitor:
                today_stats = self.message_monitor.get_today_stats()
                status["today_stats"] = {
                    "total_images_sent": today_stats.total_images_sent,
                    "scheduled_images_sent": today_stats.scheduled_images_sent,
                    "additional_images_sent": today_stats.additional_images_sent,
                    "another_one_requests": today_stats.another_one_requests
                }
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting status: {e}")
            return {"error": str(e)}
    
    def get_job_history(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get job execution history"""
        try:
            # This is a simplified version - in production you might want to persist this
            history = []
            
            for job_id, status in self.job_status.items():
                if isinstance(status, dict):
                    history.append({
                        "job_id": job_id,
                        "status": status.get("status", "unknown"),
                        "timestamp": status.get("started", status.get("completed", status.get("failed", datetime.now()))).isoformat(),
                        "result": status.get("result", status.get("error", ""))
                    })
            
            # Sort by timestamp (most recent first)
            history.sort(key=lambda x: x["timestamp"], reverse=True)
            
            return history
            
        except Exception as e:
            logger.error(f"Error getting job history: {e}")
            return []

# Singleton instance
_scheduler_instance: Optional[WhatsAppBotScheduler] = None

def get_scheduler() -> WhatsAppBotScheduler:
    """Get global scheduler instance"""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = WhatsAppBotScheduler()
    return _scheduler_instance

# Testing function
async def test_scheduler():
    """Test scheduler functionality"""
    logger.info("Testing WhatsApp Bot Scheduler...")
    
    scheduler = get_scheduler()
    
    try:
        # Test initialization
        if await scheduler.initialize():
            logger.info("✅ Scheduler initialized successfully")
            
            # Test status
            status = scheduler.get_status()
            logger.info(f"Status: {status}")
            
            # Test start
            if await scheduler.start():
                logger.info("✅ Scheduler started successfully")
                
                # Wait a bit
                await asyncio.sleep(5)
                
                # Test stop
                await scheduler.stop()
                logger.info("✅ Scheduler stopped successfully")
            else:
                logger.error("❌ Failed to start scheduler")
        else:
            logger.error("❌ Failed to initialize scheduler")
            
    except Exception as e:
        logger.error(f"❌ Scheduler test failed: {e}")
    finally:
        await scheduler.cleanup()

if __name__ == "__main__":
    import asyncio
    from .config import setup_logging
    
    setup_logging()
    asyncio.run(test_scheduler())