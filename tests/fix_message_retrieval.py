#!/usr/bin/env python3
"""
Fixed message retrieval logic for WhatsApp Web
This addresses the CSS selector issues preventing live chat reading
"""

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

def get_recent_messages_fixed(self, phone_number: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Enhanced message retrieval with multiple selector fallbacks"""
    try:
        if not await self._open_chat_by_phone(phone_number):
            logger.warning(f"Failed to open chat with {phone_number}")
            return []
        
        messages = []
        message_elements = []
        
        # Modern WhatsApp Web selectors (2025) - multiple fallbacks
        message_selectors = [
            # Primary selectors (most likely to work)
            '[data-testid="msg"]',
            'div[data-id][data-testid*="msg"]',
            
            # Secondary selectors  
            '[data-testid="msg-container"]',
            '.message-in, .message-out',
            
            # Tertiary selectors
            '[role="application"] [tabindex="-1"]',
            '._21Ahp',  # WhatsApp internal class (changes frequently)
            
            # Last resort
            'div[class*="message"]'
        ]
        
        logger.info(f"Attempting to retrieve messages from {phone_number}...")
        
        for i, selector in enumerate(message_selectors):
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    logger.info(f"✅ Found {len(elements)} messages using selector #{i+1}: {selector}")
                    message_elements = elements
                    break
                else:
                    logger.debug(f"❌ No messages found with selector #{i+1}: {selector}")
            except Exception as e:
                logger.debug(f"❌ Selector #{i+1} failed: {selector} - {e}")
        
        if not message_elements:
            logger.error(f"🚨 CRITICAL: No message elements found with any selector for {phone_number}")
            logger.error("This suggests WhatsApp Web DOM structure has changed significantly")
            
            # Debug: Print current page structure
            try:
                page_title = self.driver.title
                current_url = self.driver.current_url
                logger.error(f"Current page: {page_title} | URL: {current_url}")
                
                # Try to find any elements that might be messages
                all_divs = self.driver.find_elements(By.TAG_NAME, "div")
                logger.error(f"Total div elements on page: {len(all_divs)}")
                
            except Exception as debug_error:
                logger.error(f"Failed to debug page structure: {debug_error}")
            
            return []
            
        # Process messages with enhanced text extraction
        recent_elements = message_elements[-limit:] if len(message_elements) > limit else message_elements
        logger.info(f"Processing last {len(recent_elements)} messages...")
        
        for i, msg_element in enumerate(recent_elements):
            try:
                message_data = await self._parse_message_element_enhanced(msg_element)
                if message_data:
                    messages.append(message_data)
                    logger.debug(f"✅ Parsed message {i+1}: '{message_data.get('text', 'NO TEXT')[:50]}...'")
                else:
                    logger.warning(f"❌ Failed to parse message {i+1}")
            except Exception as e:
                logger.warning(f"❌ Exception parsing message element {i+1}: {e}")
                continue
        
        logger.info(f"✅ Successfully retrieved {len(messages)} messages from {phone_number}")
        return messages
        
    except Exception as e:
        logger.error(f"🚨 CRITICAL: Failed to get recent messages from {phone_number}: {e}")
        return []

async def _parse_message_element_enhanced(self, element) -> Optional[Dict[str, Any]]:
    """Enhanced message parsing with multiple text extraction methods"""
    try:
        # Enhanced direction detection
        element_classes = element.get_attribute("class") or ""
        element_data_id = element.get_attribute("data-id") or ""
        
        # Multiple ways to detect message direction
        is_outgoing = (
            "message-out" in element_classes or
            "msg-out" in element_classes or
            "_3i_P2" in element_classes or  # WhatsApp outgoing class
            "tail-out" in element_classes
        )
        
        # Enhanced text extraction with multiple fallbacks
        text = ""
        text_selectors = [
            # Primary text selectors (most reliable)
            '.copyable-text',
            '[data-testid="msg-text"]',
            'span.selectable-text',
            
            # Secondary selectors
            '.message-text',
            '[data-testid="conversation-panel-body"] span',
            '._11JPr',  # WhatsApp text class
            
            # Last resort
            'span',
            'div'
        ]
        
        for selector in text_selectors:
            try:
                text_elements = element.find_elements(By.CSS_SELECTOR, selector)
                if text_elements:
                    # Get text from first non-empty element
                    for text_el in text_elements:
                        potential_text = text_el.text.strip()
                        if potential_text and len(potential_text) > 0:
                            text = potential_text
                            logger.debug(f"✅ Found text using selector: {selector}")
                            break
                    if text:
                        break
            except Exception as e:
                logger.debug(f"❌ Text selector failed: {selector} - {e}")
                continue
        
        # Enhanced timestamp extraction
        timestamp = ""
        timestamp_selectors = [
            '[data-testid="msg-meta"]',
            '.msg-time',
            '._18lLQ',  # WhatsApp time class
            '[class*="time"]',
            'span[data-testid*="time"]'
        ]
        
        for selector in timestamp_selectors:
            try:
                time_element = element.find_element(By.CSS_SELECTOR, selector)
                timestamp = time_element.text.strip()
                if timestamp:
                    break
            except:
                continue
        
        # Additional message metadata
        message_data = {
            "text": text,
            "timestamp": timestamp,
            "is_outgoing": is_outgoing,
            "is_incoming": not is_outgoing,
            "element_classes": element_classes,  # For debugging
            "has_text": bool(text),
            "text_length": len(text) if text else 0
        }
        
        logger.debug(f"Parsed message: incoming={not is_outgoing}, text_length={len(text)}, text_preview='{text[:30]}...'")
        
        return message_data
        
    except Exception as e:
        logger.error(f"🚨 Enhanced message parsing failed: {e}")
        return None

# Instructions for applying the fix:
print("""
🔧 TO FIX THE MESSAGE RETRIEVAL ISSUE:

1. Replace the get_recent_messages() method in app/whatsapp_client.py with get_recent_messages_fixed()
2. Replace the _parse_message_element() method with _parse_message_element_enhanced()
3. Add better logging to see exactly what's happening

The key improvements:
✅ Multiple fallback CSS selectors for different WhatsApp Web versions
✅ Enhanced text extraction with 6+ different methods  
✅ Better error handling and debugging logs
✅ Robust message direction detection
✅ Detailed logging to diagnose issues

This should resolve the issue where the bot opens chats but doesn't detect messages.
""")