"""
Configuration management for WhatsApp Good Morning Bot
Handles environment variables, validation, and settings
"""
import os
import logging
from typing import Optional
from pathlib import Path
from pydantic import Field, validator
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    """Application settings with validation"""
    
    # Phone Numbers (required)
    grandma_phone: str = Field(..., description="Grandma's WhatsApp number with country code")
    your_phone: str = Field(..., description="Your WhatsApp number for notifications")
    
    # Scheduling Configuration
    send_time: str = Field(default="07:00", description="Time to send daily good morning (HH:MM)")
    timezone: str = Field(default="Asia/Kolkata", description="Timezone for scheduling")
    
    # Message Monitoring Settings
    max_additional_images: int = Field(default=3, description="Max 'another one' requests per day")
    response_delay: int = Field(default=3, description="Delay before sending additional image (seconds)")
    
    # Development Settings
    debug: bool = Field(default=False, description="Enable debug logging")
    test_mode: bool = Field(default=False, description="Enable test mode (hourly instead of daily)")
    
    # Chrome/Selenium Settings
    headless: bool = Field(default=True, description="Run Chrome in headless mode")
    chrome_user_data_dir: Optional[str] = Field(default=None, description="Chrome user data directory path")
    
    # File Paths
    session_dir: Path = Field(default=Path("sessions"), description="Directory to store session data")
    cache_dir: Path = Field(default=Path("cache"), description="Directory for caching images")
    log_dir: Path = Field(default=Path("logs"), description="Directory for log files")
    
    # Railway/Production Settings
    port: int = Field(default=8000, description="Port for FastAPI server")
    environment: str = Field(default="development", description="Environment (development/production)")
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
        "env_prefix": ""
    }
    
    @validator("grandma_phone", "your_phone")
    def validate_phone_numbers(cls, v):
        """Validate phone number format"""
        if not v:
            raise ValueError("Phone number is required")
        
        # Remove any spaces, dashes, or plus signs
        cleaned = v.replace(" ", "").replace("-", "").replace("+", "")
        
        # Check if it's all digits and reasonable length
        if not cleaned.isdigit():
            raise ValueError("Phone number must contain only digits (after removing spaces/dashes)")
        
        if len(cleaned) < 10 or len(cleaned) > 15:
            raise ValueError("Phone number must be between 10 and 15 digits")
        
        return cleaned
    
    @validator("send_time")
    def validate_send_time(cls, v):
        """Validate time format (HH:MM)"""
        try:
            time_parts = v.split(":")
            if len(time_parts) != 2:
                raise ValueError("Time must be in HH:MM format")
            
            hour, minute = int(time_parts[0]), int(time_parts[1])
            
            if not (0 <= hour <= 23):
                raise ValueError("Hour must be between 0 and 23")
            if not (0 <= minute <= 59):
                raise ValueError("Minute must be between 0 and 59")
                
            return v
        except (ValueError, IndexError) as e:
            raise ValueError(f"Invalid time format '{v}': {e}")
    
    @validator("max_additional_images")
    def validate_max_additional_images(cls, v):
        """Validate maximum additional images"""
        if v < 0 or v > 10:
            raise ValueError("max_additional_images must be between 0 and 10")
        return v
    
    @validator("response_delay")
    def validate_response_delay(cls, v):
        """Validate response delay"""
        if v < 1 or v > 60:
            raise ValueError("response_delay must be between 1 and 60 seconds")
        return v
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Create necessary directories
        for directory in [self.session_dir, self.cache_dir, self.log_dir]:
            directory.mkdir(parents=True, exist_ok=True)
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment.lower() == "production"
    
    @property
    def chrome_options(self) -> list:
        """Get Chrome options for Selenium"""
        options = [
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-web-security",
            "--disable-features=VizDisplayCompositor",
        ]
        
        # Only add headless if explicitly set to true
        if self.headless:
            options.append("--headless")
        else:
            # Make sure browser is visible
            options.extend([
                "--start-maximized",
                "--disable-extensions-except",
                "--load-extension",
            ])
        
        if self.chrome_user_data_dir:
            options.append(f"--user-data-dir={self.chrome_user_data_dir}")
        elif self.session_dir:
            # Use session directory for Chrome profile
            chrome_profile_dir = self.session_dir / "chrome_profile"
            chrome_profile_dir.mkdir(exist_ok=True)
            options.append(f"--user-data-dir={chrome_profile_dir}")
        
        # Production-specific options
        if self.is_production:
            options.extend([
                "--single-process",  # Railway.app recommendation
                "--disable-dev-tools",
                "--no-first-run",
                "--disable-default-apps",
                "--disable-background-timer-throttling",
                "--disable-backgrounding-occluded-windows",
                "--disable-renderer-backgrounding",
            ])
        
        return options
    
    def get_log_level(self) -> str:
        """Get appropriate log level"""
        if self.debug:
            return "DEBUG"
        elif self.is_production:
            return "WARNING"
        else:
            return "INFO"


# Global settings instance
_settings: Optional[Settings] = None

def get_settings() -> Settings:
    """Get application settings singleton"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings

def setup_logging():
    """Setup application logging"""
    settings = get_settings()
    
    # Create logs directory
    settings.log_dir.mkdir(exist_ok=True)
    
    # Configure logging
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(settings.get_log_level())
    console_formatter = logging.Formatter(log_format)
    console_handler.setFormatter(console_formatter)
    
    # File handler
    log_file = settings.log_dir / "whatsapp_bot.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter(log_format)
    file_handler.setFormatter(file_formatter)
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Suppress noisy third-party loggers
    logging.getLogger("selenium").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)
    
    logger = logging.getLogger(__name__)
    logger.info(f"Logging setup complete. Level: {settings.get_log_level()}")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")

def validate_environment():
    """Validate that all required environment variables are set"""
    try:
        settings = get_settings()
        
        # Check critical settings
        required_fields = ["grandma_phone", "your_phone"]
        missing_fields = []
        
        for field in required_fields:
            if not getattr(settings, field, None):
                missing_fields.append(field.upper())
        
        if missing_fields:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_fields)}")
        
        logger = logging.getLogger(__name__)
        logger.info("Environment validation successful")
        logger.info(f"Grandma's phone: {settings.grandma_phone}")
        logger.info(f"Your phone: {settings.your_phone}")
        logger.info(f"Send time: {settings.send_time} ({settings.timezone})")
        logger.info(f"Max additional images: {settings.max_additional_images}")
        
        return True
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Environment validation failed: {e}")
        raise

# Example usage and testing
if __name__ == "__main__":
    # Test configuration loading
    try:
        setup_logging()
        validate_environment()
        settings = get_settings()
        print("✅ Configuration loaded successfully!")
        print(f"Settings: {settings.dict()}")
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        print("Please check your .env file and ensure all required variables are set.")