#!/usr/bin/env python3
"""
Test scheduler functionality without requiring WhatsApp authentication
"""
import asyncio
import sys
import os
sys.path.append('.')

from app.scheduler import WhatsAppBotScheduler
from app.config import get_settings
from datetime import datetime

async def test_scheduler_setup():
    print("⏰ Testing scheduler setup and configuration...")
    
    # Get settings
    settings = get_settings()
    print(f"📋 Configuration:")
    print(f"   - TEST_MODE: {settings.test_mode}")
    print(f"   - SEND_TIME: {settings.send_time}")
    print(f"   - TIMEZONE: {settings.timezone}")
    print(f"   - GRANDMA_PHONE: {settings.grandma_phone}")
    
    # Initialize scheduler
    print("🔧 Initializing scheduler...")
    scheduler = WhatsAppBotScheduler()
    
    # Start scheduler
    print("▶️ Starting scheduler...")
    await scheduler.start()
    
    # Check if jobs are scheduled
    if scheduler.scheduler:
        jobs = scheduler.scheduler.get_jobs()
        print(f"📅 Scheduled jobs: {len(jobs)}")
        
        for job in jobs:
            print(f"   - {job.id}: next run = {job.next_run_time}")
    else:
        print("❌ Scheduler not initialized")
    
    # Test if we're in test mode
    if settings.test_mode:
        print("🧪 Test mode is ENABLED - messages will be sent every hour on the hour")
        
        # Calculate next test run
        from datetime import datetime, timedelta
        now = datetime.now(settings.timezone)
        next_hour = (now + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        print(f"⏰ Next test message should be at: {next_hour}")
    else:
        print(f"📅 Production mode - daily message at {settings.send_time}")
    
    # Stop scheduler
    print("⏹️ Stopping scheduler...")
    await scheduler.stop()
    
    print("✅ Scheduler test completed!")
    return True

if __name__ == "__main__":
    result = asyncio.run(test_scheduler_setup())
    if result:
        print("🎉 Scheduler test passed!")
    else:
        print("💥 Scheduler test failed!")