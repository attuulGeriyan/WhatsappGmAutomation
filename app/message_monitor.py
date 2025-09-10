"""
Message Monitor for detecting "another one" requests from grandma
Handles real-time message monitoring and response triggering
"""
import asyncio
import re
import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from pathlib import Path
import json

from .config import get_settings
from .whatsapp_client import WhatsAppClient
from .image_service import ImageService

logger = logging.getLogger(__name__)

@dataclass
class MessageRequest:
    """Represents a message request from grandma"""
    timestamp: datetime
    message_text: str
    phone_number: str
    request_type: str  # "another_one", "thanks", "good_morning", etc.
    processed: bool = False

@dataclass
class DailyStats:
    """Daily statistics for message monitoring"""
    date: str
    total_images_sent: int = 0
    scheduled_images_sent: int = 0
    additional_images_sent: int = 0
    another_one_requests: int = 0
    last_request_time: Optional[datetime] = None
    requests: List[MessageRequest] = field(default_factory=list)
    
    def can_send_additional(self, max_additional: int) -> bool:
        """Check if we can send another additional image today"""
        return self.additional_images_sent < max_additional
    
    def add_request(self, request: MessageRequest):
        """Add a new request to today's stats"""
        self.requests.append(request)
        if request.request_type == "another_one":
            self.another_one_requests += 1
            self.last_request_time = request.timestamp

class MessageMonitor:
    """Monitor WhatsApp messages for 'another one' requests"""
    
    def __init__(self, whatsapp_client: WhatsAppClient, image_service: ImageService):
        self.settings = get_settings()
        self.whatsapp_client = whatsapp_client
        self.image_service = image_service
        
        self.stats_file = self.settings.cache_dir / "daily_stats.json"
        self.daily_stats: Dict[str, DailyStats] = {}
        self.monitoring = False
        
        # Patterns for detecting "another one" requests (case insensitive)
        self.another_one_patterns = [
            r'\banother\s+one\b',
            r'\bone\s+more\b',
            r'\bmore\s+please\b',
            r'\bmore\s+pic\b',
            r'\bmore\s+image\b',
            r'\banother\s+pic\b',
            r'\banother\s+image\b',
            r'\bsend\s+another\b',
            r'\bsend\s+more\b',
            r'\bone\s+more\s+please\b',
            r'\banother\s+please\b',
        ]
        
        # Patterns for thank you messages (to stop sending more)
        self.thanks_patterns = [
            r'\bthank\s*you\b',
            r'\bthanks\b',
            r'\bthx\b',
            r'\bgood\b',
            r'\bnice\b',
            r'\bbeautiful\b',
            r'\blovely\b',
            r'\bwonderful\b',
        ]
        
        self._load_daily_stats()
    
    async def start_monitoring(self):
        """Start monitoring messages from grandma"""
        if self.monitoring:
            logger.info("Message monitoring is already running")
            return
        
        self.monitoring = True
        logger.info(f"Starting message monitoring for {self.settings.grandma_phone}")
        
        try:
            # Start monitoring in background
            asyncio.create_task(self._monitor_loop())
            logger.info("Message monitoring started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start message monitoring: {e}")
            self.monitoring = False
            raise
    
    def stop_monitoring(self):
        """Stop message monitoring"""
        self.monitoring = False
        logger.info("Message monitoring stopped")
    
    async def _monitor_loop(self):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                await self._check_for_messages()
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(30)  # Wait longer on error
                
                # Try to reconnect WhatsApp if needed
                if not self.whatsapp_client.is_connected():
                    logger.warning("WhatsApp connection lost, attempting to reconnect...")
                    try:
                        await self.whatsapp_client.initialize()
                    except Exception as reconnect_error:
                        logger.error(f"Reconnection failed: {reconnect_error}")
                        await asyncio.sleep(60)  # Wait before next attempt
    
    async def _check_for_messages(self):
        """Check for new messages from grandma"""
        try:
            # Get recent messages from grandma
            messages = await self.whatsapp_client.get_recent_messages(
                self.settings.grandma_phone, 
                limit=5
            )
            
            # Process only incoming messages
            incoming_messages = [msg for msg in messages if msg.get("is_incoming", False)]
            
            for message in incoming_messages:
                await self._process_message(message)
                
        except Exception as e:
            logger.error(f"Error checking messages: {e}")
    
    async def _process_message(self, message: Dict[str, Any]):
        """Process a single message for requests"""
        try:
            message_text = message.get("text", "").strip().lower()
            timestamp = datetime.now()  # Use current time since WhatsApp timestamps are relative
            
            if not message_text:
                return
            
            # Skip if we've already processed this message recently
            if await self._is_duplicate_message(message_text, timestamp):
                return
            
            logger.info(f"Processing message: '{message_text}'")
            
            # Detect message type
            request_type = self._classify_message(message_text)
            
            if request_type == "another_one":
                await self._handle_another_one_request(message_text, timestamp)
            elif request_type == "thanks":
                await self._handle_thanks_message(message_text, timestamp)
            
            # Record the message
            request = MessageRequest(
                timestamp=timestamp,
                message_text=message.get("text", ""),
                phone_number=self.settings.grandma_phone,
                request_type=request_type
            )
            
            today = date.today().isoformat()
            if today not in self.daily_stats:
                self.daily_stats[today] = DailyStats(date=today)
            
            self.daily_stats[today].add_request(request)
            self._save_daily_stats()
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
    
    def _classify_message(self, message_text: str) -> str:
        """Classify message type based on content"""
        message_lower = message_text.lower()
        
        # Check for "another one" patterns
        for pattern in self.another_one_patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                logger.info(f"Detected 'another one' request: '{message_text}'")
                return "another_one"
        
        # Check for thanks patterns
        for pattern in self.thanks_patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                logger.info(f"Detected thanks message: '{message_text}'")
                return "thanks"
        
        return "unknown"
    
    async def _handle_another_one_request(self, message_text: str, timestamp: datetime):
        """Handle 'another one' request from grandma"""
        try:
            today = date.today().isoformat()
            
            # Get or create today's stats
            if today not in self.daily_stats:
                self.daily_stats[today] = DailyStats(date=today)
            
            stats = self.daily_stats[today]
            
            # Check if we can send additional images
            if not stats.can_send_additional(self.settings.max_additional_images):
                logger.info(f"Daily limit reached ({self.settings.max_additional_images}), cannot send more images")
                
                # Send polite limit message
                limit_message = f"Sorry dear, I've already sent you {self.settings.max_additional_images} extra images today! 😊 I'll send fresh ones tomorrow morning. ❤️"
                await self.whatsapp_client.send_message_to_contact(
                    self.settings.grandma_phone,
                    limit_message
                )
                return
            
            # Check rate limiting (prevent spam)
            if stats.last_request_time:
                time_since_last = timestamp - stats.last_request_time
                if time_since_last < timedelta(minutes=2):
                    logger.info("Rate limiting: Too soon since last request")
                    return
            
            logger.info(f"Processing 'another one' request - sending additional image")
            
            # Add delay to seem more natural
            await asyncio.sleep(self.settings.response_delay)
            
            # Generate and send additional image
            image_data = await self.image_service.get_additional_image(today)
            
            if image_data:
                success = await self.whatsapp_client.send_image_to_contact(
                    self.settings.grandma_phone,
                    image_data,
                    caption="Here's another one for you! 😊"
                )
                
                if success:
                    stats.additional_images_sent += 1
                    stats.total_images_sent += 1
                    logger.info(f"Additional image sent successfully (#{stats.additional_images_sent})")
                    
                    # Notify yourself
                    await self.whatsapp_client.notify_status(
                        self.settings.your_phone,
                        f"Sent additional image to grandma (#{stats.additional_images_sent}/{self.settings.max_additional_images})"
                    )
                else:
                    logger.error("Failed to send additional image")
            else:
                logger.error("Failed to generate additional image")
                
        except Exception as e:
            logger.error(f"Error handling 'another one' request: {e}")
    
    async def _handle_thanks_message(self, message_text: str, timestamp: datetime):
        """Handle thank you message from grandma"""
        try:
            logger.info("Received thanks message from grandma")
            
            # Could implement logic to temporarily reduce additional image sending
            # or send a nice response back
            
            # Optional: Send a sweet reply
            if "beautiful" in message_text.lower() or "lovely" in message_text.lower():
                response = "So happy you liked it! ❤️ Have a wonderful day!"
                await asyncio.sleep(2)  # Brief delay
                await self.whatsapp_client.send_message_to_contact(
                    self.settings.grandma_phone,
                    response
                )
                
        except Exception as e:
            logger.error(f"Error handling thanks message: {e}")
    
    async def _is_duplicate_message(self, message_text: str, timestamp: datetime) -> bool:
        """Check if we've processed this message recently (prevent duplicates)"""
        try:
            today = date.today().isoformat()
            if today not in self.daily_stats:
                return False
            
            # Check recent requests (last 5 minutes)
            recent_cutoff = timestamp - timedelta(minutes=5)
            
            for request in self.daily_stats[today].requests:
                if (request.timestamp > recent_cutoff and 
                    request.message_text.lower() == message_text.lower()):
                    return True
            
            return False
            
        except Exception as e:
            logger.warning(f"Error checking for duplicate message: {e}")
            return False
    
    def _load_daily_stats(self):
        """Load daily stats from file"""
        try:
            if self.stats_file.exists():
                with open(self.stats_file, 'r') as f:
                    data = json.load(f)
                
                # Convert loaded data to DailyStats objects
                for date_str, stats_data in data.items():
                    stats = DailyStats(
                        date=date_str,
                        total_images_sent=stats_data.get("total_images_sent", 0),
                        scheduled_images_sent=stats_data.get("scheduled_images_sent", 0),
                        additional_images_sent=stats_data.get("additional_images_sent", 0),
                        another_one_requests=stats_data.get("another_one_requests", 0)
                    )
                    
                    # Load last request time
                    if stats_data.get("last_request_time"):
                        stats.last_request_time = datetime.fromisoformat(
                            stats_data["last_request_time"]
                        )
                    
                    # Load requests
                    for req_data in stats_data.get("requests", []):
                        request = MessageRequest(
                            timestamp=datetime.fromisoformat(req_data["timestamp"]),
                            message_text=req_data["message_text"],
                            phone_number=req_data["phone_number"],
                            request_type=req_data["request_type"],
                            processed=req_data.get("processed", False)
                        )
                        stats.requests.append(request)
                    
                    self.daily_stats[date_str] = stats
                
                logger.info(f"Loaded daily stats for {len(self.daily_stats)} days")
                
        except Exception as e:
            logger.warning(f"Could not load daily stats: {e}")
            self.daily_stats = {}
    
    def _save_daily_stats(self):
        """Save daily stats to file"""
        try:
            # Convert DailyStats to serializable format
            data = {}
            for date_str, stats in self.daily_stats.items():
                data[date_str] = {
                    "date": stats.date,
                    "total_images_sent": stats.total_images_sent,
                    "scheduled_images_sent": stats.scheduled_images_sent,
                    "additional_images_sent": stats.additional_images_sent,
                    "another_one_requests": stats.another_one_requests,
                    "last_request_time": stats.last_request_time.isoformat() if stats.last_request_time else None,
                    "requests": [
                        {
                            "timestamp": req.timestamp.isoformat(),
                            "message_text": req.message_text,
                            "phone_number": req.phone_number,
                            "request_type": req.request_type,
                            "processed": req.processed
                        }
                        for req in stats.requests
                    ]
                }
            
            with open(self.stats_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Could not save daily stats: {e}")
    
    def get_today_stats(self) -> DailyStats:
        """Get today's statistics"""
        today = date.today().isoformat()
        if today not in self.daily_stats:
            self.daily_stats[today] = DailyStats(date=today)
        return self.daily_stats[today]
    
    def get_stats_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get summary statistics for the last N days"""
        try:
            summary = {
                "total_days": 0,
                "total_images_sent": 0,
                "total_additional_images": 0,
                "total_another_one_requests": 0,
                "daily_breakdown": {}
            }
            
            # Get last N days
            today = date.today()
            for i in range(days):
                check_date = (today - timedelta(days=i)).isoformat()
                
                if check_date in self.daily_stats:
                    stats = self.daily_stats[check_date]
                    summary["total_days"] += 1
                    summary["total_images_sent"] += stats.total_images_sent
                    summary["total_additional_images"] += stats.additional_images_sent
                    summary["total_another_one_requests"] += stats.another_one_requests
                    
                    summary["daily_breakdown"][check_date] = {
                        "images_sent": stats.total_images_sent,
                        "additional_images": stats.additional_images_sent,
                        "requests": stats.another_one_requests
                    }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating stats summary: {e}")
            return {}
    
    def cleanup_old_stats(self, days_to_keep: int = 30):
        """Clean up old statistics"""
        try:
            cutoff_date = date.today() - timedelta(days=days_to_keep)
            dates_to_remove = []
            
            for date_str in self.daily_stats:
                try:
                    stat_date = datetime.fromisoformat(date_str).date()
                    if stat_date < cutoff_date:
                        dates_to_remove.append(date_str)
                except Exception:
                    continue
            
            for date_str in dates_to_remove:
                del self.daily_stats[date_str]
            
            if dates_to_remove:
                self._save_daily_stats()
                logger.info(f"Cleaned up stats for {len(dates_to_remove)} old days")
                
        except Exception as e:
            logger.warning(f"Error during stats cleanup: {e}")

# Testing function
async def test_message_monitor():
    """Test message monitor functionality"""
    from .whatsapp_client import WhatsAppClient
    from .image_service import ImageService
    
    logger.info("Testing message monitor...")
    
    try:
        # Create test instances (mock for testing)
        whatsapp_client = WhatsAppClient()
        image_service = ImageService()
        monitor = MessageMonitor(whatsapp_client, image_service)
        
        # Test pattern matching
        test_messages = [
            "another one please",
            "Another One",
            "ANOTHER ONE",
            "send another pic",
            "one more please",
            "thank you",
            "beautiful",
            "hello there",
            "good morning"
        ]
        
        for msg in test_messages:
            msg_type = monitor._classify_message(msg)
            logger.info(f"'{msg}' -> {msg_type}")
        
        logger.info("✅ Message monitor test completed")
        
    except Exception as e:
        logger.error(f"❌ Message monitor test failed: {e}")

if __name__ == "__main__":
    import asyncio
    from .config import setup_logging
    
    setup_logging()
    asyncio.run(test_message_monitor())