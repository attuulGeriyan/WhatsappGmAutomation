"""
WhatsApp Web Client using Selenium
Handles sending messages, images, and monitoring for responses
"""
import time
import logging
import asyncio
import json
import pickle
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import base64
import io
from PIL import Image

from .config import get_settings

logger = logging.getLogger(__name__)

class WhatsAppClient:
    """WhatsApp Web automation client"""
    
    def __init__(self):
        self.settings = get_settings()
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.is_authenticated = False
        self.session_file = self.settings.session_dir / "whatsapp_session.pkl"
        self.last_messages: Dict[str, List[Dict]] = {}
        
    async def initialize(self) -> bool:
        """Initialize WhatsApp Web client"""
        try:
            logger.info("Initializing WhatsApp Web client...")
            
            # Setup Chrome options
            chrome_options = Options()
            for option in self.settings.chrome_options:
                chrome_options.add_argument(option)
            
            # Additional WhatsApp-specific options
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # User agent to avoid detection
            chrome_options.add_argument(
                "--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            # Setup Chrome driver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 20)
            
            # Navigate to WhatsApp Web
            self.driver.get("https://web.whatsapp.com")
            logger.info("Navigating to WhatsApp Web...")
            
            # Try to restore session
            if await self._restore_session():
                logger.info("Session restored successfully")
                self.is_authenticated = True
                return True
            
            # Wait for QR code scan
            logger.info("Please scan the QR code in WhatsApp Web...")
            if await self._wait_for_authentication():
                await self._save_session()
                logger.info("Authentication successful!")
                self.is_authenticated = True
                return True
            else:
                logger.error("Authentication failed or timed out")
                return False
                
        except Exception as e:
            logger.error(f"Failed to initialize WhatsApp client: {e}")
            await self.cleanup()
            return False
    
    async def _restore_session(self) -> bool:
        """Try to restore previous session"""
        try:
            if not self.session_file.exists():
                return False
            
            logger.info("Attempting to restore previous session...")
            
            # Load cookies
            with open(self.session_file, 'rb') as f:
                session_data = pickle.load(f)
            
            # Add cookies to current session
            for cookie in session_data.get('cookies', []):
                try:
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    logger.warning(f"Failed to add cookie: {e}")
            
            # Refresh page to apply cookies
            self.driver.refresh()
            
            # Wait a bit for page to load
            await asyncio.sleep(3)
            
            # Check if we're logged in (look for chat list)
            try:
                self.wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="chat-list"]'))
                )
                logger.info("Session restored successfully")
                return True
            except TimeoutException:
                logger.info("Session restore failed, need to scan QR code")
                return False
                
        except Exception as e:
            logger.warning(f"Session restore failed: {e}")
            return False
    
    async def _wait_for_authentication(self, timeout: int = 120) -> bool:
        """Wait for QR code scan and authentication"""
        try:
            logger.info(f"Waiting for QR code scan (timeout: {timeout}s)...")
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                try:
                    # Multiple ways to detect successful login
                    success_indicators = [
                        '[data-testid="chat-list"]',
                        '[data-testid="search"]',
                        '[aria-label="Search input textbox"]',
                        '[data-testid="search-input"]',
                        '.two',  # WhatsApp Web container
                        '#side',  # Side panel
                        '[data-testid="chatlist-header"]'
                    ]
                    
                    for selector in success_indicators:
                        try:
                            element = self.driver.find_element(By.CSS_SELECTOR, selector)
                            if element and element.is_displayed():
                                logger.info(f"Authentication successful! Found element: {selector}")
                                return True
                        except NoSuchElementException:
                            continue
                    
                    # Check if QR code is still present
                    try:
                        qr_selectors = [
                            '[data-testid="qr-code"]',
                            '[data-ref="qr-code"]',
                            '.landing-wrapper',
                            'canvas'
                        ]
                        qr_found = False
                        for qr_selector in qr_selectors:
                            try:
                                qr_element = self.driver.find_element(By.CSS_SELECTOR, qr_selector)
                                if qr_element and qr_element.is_displayed():
                                    qr_found = True
                                    break
                            except NoSuchElementException:
                                continue
                        
                        if qr_found:
                            logger.info("QR code still visible, waiting for scan...")
                        else:
                            # QR code gone but no success indicators - might be loading
                            logger.info("QR code not visible, checking for loading state...")
                            
                    except Exception:
                        pass
                    
                    await asyncio.sleep(3)  # Increased wait time
                    
                except Exception as check_error:
                    logger.warning(f"Error checking authentication status: {check_error}")
                    await asyncio.sleep(3)
            
            logger.error("Authentication timeout")
            return False
            
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return False
    
    async def _save_session(self):
        """Save current session for future use"""
        try:
            session_data = {
                'cookies': self.driver.get_cookies(),
                'timestamp': datetime.now().isoformat()
            }
            
            with open(self.session_file, 'wb') as f:
                pickle.dump(session_data, f)
            
            logger.info("Session saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save session: {e}")
    
    async def send_image_to_contact(self, phone_number: str, image_data: bytes, caption: str = "") -> bool:
        """Send image to a specific contact"""
        try:
            if not self.is_authenticated:
                logger.error("WhatsApp client not authenticated")
                return False
            
            logger.info(f"Sending image to {phone_number}")
            
            # Navigate to chat with phone number
            if not await self._open_chat_by_phone(phone_number):
                return False
            
            # Save image to temporary file
            temp_image_path = self.settings.cache_dir / f"temp_image_{int(time.time())}.jpg"
            with open(temp_image_path, 'wb') as f:
                f.write(image_data)
            
            try:
                # Find and click attachment button
                attachment_button = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="clip"]'))
                )
                attachment_button.click()
                
                # Wait for menu and click photo/video option
                await asyncio.sleep(1)
                photo_input = self.wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, 'input[accept*="image"]'))
                )
                
                # Upload the image
                photo_input.send_keys(str(temp_image_path.absolute()))
                
                # Wait for image to load and add caption if provided
                if caption:
                    await asyncio.sleep(2)
                    try:
                        caption_box = self.wait.until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="image-caption-input"]'))
                        )
                        caption_box.send_keys(caption)
                    except TimeoutException:
                        logger.warning("Could not add caption to image")
                
                # Send the image
                await asyncio.sleep(1)
                send_button = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="send"]'))
                )
                send_button.click()
                
                # Wait for message to be sent
                await asyncio.sleep(3)
                
                logger.info(f"Image sent successfully to {phone_number}")
                return True
                
            finally:
                # Clean up temporary file
                if temp_image_path.exists():
                    temp_image_path.unlink()
            
        except Exception as e:
            logger.error(f"Failed to send image to {phone_number}: {e}")
            return False
    
    async def send_message_to_contact(self, phone_number: str, message: str) -> bool:
        """Send text message to a specific contact"""
        try:
            if not self.is_authenticated:
                logger.error("WhatsApp client not authenticated")
                return False
            
            logger.info(f"Sending message to {phone_number}: {message}")
            
            # Navigate to chat with phone number
            if not await self._open_chat_by_phone(phone_number):
                return False
            
            # Find message input box and send message
            message_input = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="message-composer"]'))
            )
            
            message_input.click()
            message_input.clear()
            message_input.send_keys(message)
            message_input.send_keys(Keys.ENTER)
            
            await asyncio.sleep(2)
            logger.info(f"Message sent successfully to {phone_number}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send message to {phone_number}: {e}")
            return False
    
    async def _open_chat_by_phone(self, phone_number: str, max_retries: int = 3) -> bool:
        """Open chat with specific phone number with retry limit"""
        for attempt in range(max_retries):
            try:
                logger.info(f"Opening chat with {phone_number} (attempt {attempt + 1}/{max_retries})")
                
                # Use WhatsApp Web direct link to phone number
                chat_url = f"https://web.whatsapp.com/send?phone={phone_number}&text="
                logger.info(f"Opening chat URL: {chat_url}")
                self.driver.get(chat_url)
                
                # Wait for chat to load
                await asyncio.sleep(6)
                
                # Check multiple indicators that chat is loaded
                chat_indicators = [
                    '[data-testid="message-composer"]',
                    '[data-testid="conversation-compose-box-input"]',
                    '[contenteditable="true"][data-tab="10"]',
                    '[role="textbox"]',
                    '.selectable-text',
                    '[data-testid="conversation-header"]'
                ]
                
                for indicator in chat_indicators:
                    try:
                        element = self.driver.find_element(By.CSS_SELECTOR, indicator)
                        if element and element.is_displayed():
                            logger.info(f"Chat opened successfully with {phone_number} (found: {indicator})")
                            return True
                    except NoSuchElementException:
                        continue
                
                # If direct link didn't work, try search method (only once)
                if attempt == 0:
                    logger.warning(f"Direct chat link didn't load properly for {phone_number}, trying search...")
                    if await self._search_and_open_chat(phone_number):
                        return True
                
                # Wait before retry
                if attempt < max_retries - 1:
                    logger.info(f"Retrying chat open in 5 seconds...")
                    await asyncio.sleep(5)
                    
            except Exception as e:
                logger.error(f"Error opening chat with {phone_number} (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)
        
        logger.error(f"Failed to open chat with {phone_number} after {max_retries} attempts")
        return False
    
    async def _search_and_open_chat(self, phone_number: str) -> bool:
        """Search for contact and open chat"""
        try:
            # Go back to main WhatsApp page with recovery
            logger.info("Going back to WhatsApp main page for search")
            await self._ensure_whatsapp_loaded()
            
            # Wait for page to stabilize
            await asyncio.sleep(3)
            
            # Try multiple search box selectors
            search_selectors = [
                '[data-testid="search-input"]',
                '[aria-label="Search input textbox"]',
                '[data-testid="search"]',
                'input[type="text"]'
            ]
            
            search_box = None
            for selector in search_selectors:
                try:
                    search_box = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if search_box and search_box.is_displayed():
                        logger.info(f"Found search box with selector: {selector}")
                        break
                except NoSuchElementException:
                    continue
            
            if not search_box:
                logger.error("Could not find search box after recovery")
                return False
            
            # Click and search
            search_box.click()
            await asyncio.sleep(1)
            search_box.clear()
            search_box.send_keys(phone_number)
            await asyncio.sleep(4)
            
            # Look for search results
            result_selectors = [
                '[data-testid="cell-frame-container"]',
                '[data-testid="list-item"]', 
                '.zoWT4',
                '._2nY6U'
            ]
            
            for selector in result_selectors:
                try:
                    results = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if results:
                        logger.info(f"Found {len(results)} search results with selector: {selector}")
                        results[0].click()
                        await asyncio.sleep(3)
                        
                        # Check if chat opened
                        chat_indicators = [
                            '[data-testid="message-composer"]',
                            '[data-testid="conversation-compose-box-input"]',
                            '[role="textbox"]'
                        ]
                        
                        for indicator in chat_indicators:
                            try:
                                element = self.driver.find_element(By.CSS_SELECTOR, indicator)
                                if element and element.is_displayed():
                                    logger.info(f"Chat opened via search for {phone_number}")
                                    return True
                            except NoSuchElementException:
                                continue
                                
                except Exception as e:
                    logger.warning(f"Error with result selector {selector}: {e}")
                    continue
            
            logger.error(f"Could not find or open chat for {phone_number} via search")
            return False
                
        except Exception as e:
            logger.error(f"Search and open chat failed: {e}")
            return False
    
    async def get_recent_messages(self, phone_number: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent messages from a specific contact"""
        try:
            if not await self._open_chat_by_phone(phone_number):
                return []
            
            messages = []
            
            # Find message elements - using working selector from debug
            message_elements = self.driver.find_elements(
                By.CSS_SELECTOR, 
                '.message-in, .message-out'
            )
            
            # Get last 'limit' messages
            recent_elements = message_elements[-limit:] if len(message_elements) > limit else message_elements
            
            for msg_element in recent_elements:
                try:
                    # Extract message data
                    message_data = await self._parse_message_element(msg_element)
                    if message_data:
                        messages.append(message_data)
                except Exception as e:
                    logger.warning(f"Failed to parse message element: {e}")
                    continue
            
            return messages
            
        except Exception as e:
            logger.error(f"Failed to get recent messages from {phone_number}: {e}")
            return []
    
    async def _parse_message_element(self, element) -> Optional[Dict[str, Any]]:
        """Parse individual message element"""
        try:
            # Determine if message is incoming or outgoing
            is_outgoing = "message-out" in element.get_attribute("class")
            
            # Get message text - using working selector from debug
            try:
                text_element = element.find_element(By.CSS_SELECTOR, '.copyable-text')
                text = text_element.text.strip()
            except NoSuchElementException:
                text = ""
            
            # Get timestamp
            try:
                time_element = element.find_element(By.CSS_SELECTOR, '[data-testid="msg-meta"]')
                timestamp = time_element.text.strip()
            except NoSuchElementException:
                timestamp = ""
            
            return {
                "text": text,
                "timestamp": timestamp,
                "is_outgoing": is_outgoing,
                "is_incoming": not is_outgoing
            }
            
        except Exception as e:
            logger.warning(f"Failed to parse message element: {e}")
            return None
    
    async def monitor_messages(self, phone_number: str, callback: Callable[[Dict], None]) -> None:
        """Monitor messages from a specific contact (for 'another one' detection)"""
        try:
            if not await self._open_chat_by_phone(phone_number):
                logger.error(f"Cannot monitor messages - failed to open chat with {phone_number}")
                return
            
            logger.info(f"Starting message monitoring for {phone_number}")
            last_message_count = 0
            
            while True:
                try:
                    # Get current messages
                    messages = await self.get_recent_messages(phone_number, limit=5)
                    
                    # Check for new incoming messages
                    incoming_messages = [msg for msg in messages if msg["is_incoming"]]
                    
                    if len(incoming_messages) > last_message_count:
                        # New message detected
                        new_messages = incoming_messages[last_message_count:]
                        for message in new_messages:
                            await callback(message)
                        
                        last_message_count = len(incoming_messages)
                    
                    # Wait before next check
                    await asyncio.sleep(5)  # Check every 5 seconds
                    
                except Exception as e:
                    logger.error(f"Error in message monitoring: {e}")
                    await asyncio.sleep(10)  # Wait longer on error
                    
        except Exception as e:
            logger.error(f"Message monitoring failed for {phone_number}: {e}")
    
    async def notify_status(self, your_phone: str, message: str) -> bool:
        """Send status notification to your phone"""
        try:
            return await self.send_message_to_contact(your_phone, f"🤖 WhatsApp Bot: {message}")
        except Exception as e:
            logger.error(f"Failed to send status notification: {e}")
            return False
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            if self.driver:
                self.driver.quit()
                logger.info("WhatsApp client cleaned up")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")
    
    def is_connected(self) -> bool:
        """Check if WhatsApp client is connected with better state management"""
        try:
            if not self.driver or not self.is_authenticated:
                return False
            
            # Give WhatsApp time to stabilize if navigating
            try:
                current_url = self.driver.current_url
                if 'send?phone=' in current_url:
                    # We're in a send link, wait a moment for transition
                    import time
                    time.sleep(2)
            except:
                pass
            
            # Use multiple indicators to check if WhatsApp is connected
            connection_indicators = [
                '[data-testid="chat-list"]',
                '[data-testid="search"]',
                '[aria-label="Search input textbox"]',
                '[data-testid="search-input"]',
                '.two',  # WhatsApp Web container
                '[data-testid="side"]',
                '[data-testid="chat-list-search"]',
                '[data-testid="conversation-header"]'  # If in a chat
            ]
            
            for selector in connection_indicators:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if element and element.is_displayed():
                        return True
                except:
                    continue
            
            return False
            
        except Exception:
            return False
    
    async def _ensure_whatsapp_loaded(self) -> bool:
        """Ensure WhatsApp Web is properly loaded and recover if needed"""
        try:
            self.driver.get("https://web.whatsapp.com")
            await asyncio.sleep(5)
            
            # Check if we need to re-authenticate
            if not self.is_connected():
                logger.info("WhatsApp not loaded properly, attempting recovery...")
                
                # Try to restore session
                if await self._restore_session():
                    await asyncio.sleep(3)
                    if self.is_connected():
                        return True
                
                logger.warning("WhatsApp recovery failed, but continuing...")
            
            return True
            
        except Exception as e:
            logger.error(f"Error ensuring WhatsApp loaded: {e}")
            return False

# Testing function
async def test_whatsapp_client():
    """Test WhatsApp client functionality"""
    client = WhatsAppClient()
    
    try:
        logger.info("Testing WhatsApp client initialization...")
        
        if await client.initialize():
            logger.info("✅ WhatsApp client initialized successfully")
            
            # Test connection
            if client.is_connected():
                logger.info("✅ WhatsApp client is connected")
            else:
                logger.warning("⚠️  WhatsApp client connection issues")
                
        else:
            logger.error("❌ WhatsApp client initialization failed")
            
    except Exception as e:
        logger.error(f"❌ WhatsApp client test failed: {e}")
    finally:
        await client.cleanup()

if __name__ == "__main__":
    import asyncio
    from .config import setup_logging
    
    setup_logging()
    asyncio.run(test_whatsapp_client())