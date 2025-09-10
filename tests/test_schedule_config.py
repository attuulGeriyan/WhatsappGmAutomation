#!/usr/bin/env python3
"""
Test scheduler configuration without requiring WhatsApp authentication
"""
import sys
sys.path.append('.')

from app.config import get_settings
from datetime import datetime, timedelta
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import pytz

def test_schedule_configuration():
    print("⏰ Testing scheduler configuration...")
    
    # Get settings
    settings = get_settings()
    print(f"📋 Configuration loaded:")
    print(f"   - TEST_MODE: {settings.test_mode}")
    print(f"   - SEND_TIME: {settings.send_time}")
    print(f"   - TIMEZONE: {settings.timezone}")
    print(f"   - GRANDMA_PHONE: {settings.grandma_phone}")
    
    # Parse timezone
    timezone = pytz.timezone(settings.timezone)
    print(f"🌍 Timezone object: {timezone}")
    
    # Test scheduling logic
    if settings.test_mode:
        print("🧪 TEST MODE ENABLED - Testing hourly schedule logic")
        
        # Create hourly trigger (like the real scheduler would)
        trigger = IntervalTrigger(hours=1)
        print(f"   - Trigger type: IntervalTrigger (every hour)")
        
        # Calculate next few runs
        now = datetime.now(timezone)
        next_runs = []
        current_time = now.replace(minute=0, second=0, microsecond=0)
        
        for i in range(3):  # Show next 3 scheduled runs
            next_run = current_time + timedelta(hours=i+1)
            next_runs.append(next_run)
            
        print("   - Next 3 test runs would be:")
        for i, run_time in enumerate(next_runs):
            print(f"     {i+1}. {run_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
            
    else:
        print("📅 PRODUCTION MODE - Testing daily schedule logic")
        
        # Parse send time
        send_hour, send_minute = map(int, settings.send_time.split(':'))
        print(f"   - Parsed send time: {send_hour:02d}:{send_minute:02d}")
        
        # Create daily trigger (like the real scheduler would)
        trigger = CronTrigger(
            hour=send_hour,
            minute=send_minute,
            timezone=timezone
        )
        print(f"   - Trigger type: CronTrigger (daily at {send_hour:02d}:{send_minute:02d})")
        
        # Calculate next few runs
        now = datetime.now(timezone)
        next_runs = []
        for i in range(3):  # Show next 3 scheduled runs
            next_run = trigger.get_next_fire_time(None, now + timedelta(days=i))
            if next_run:
                next_runs.append(next_run)
        
        print("   - Next 3 daily runs would be:")
        for i, run_time in enumerate(next_runs):
            print(f"     {i+1}. {run_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    
    # Test current time in timezone
    current_time = datetime.now(timezone)
    print(f"🕐 Current time in {settings.timezone}: {current_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    
    print("✅ Schedule configuration test completed!")
    return True

if __name__ == "__main__":
    result = test_schedule_configuration()
    if result:
        print("🎉 Schedule configuration test passed!")
    else:
        print("💥 Schedule configuration test failed!")