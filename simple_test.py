#!/usr/bin/env python3
"""
Simple test to directly test WhatsApp message sending with manual QR scanning
"""
import asyncio
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

async def send_simple_message():
    print("🚀 Starting simple WhatsApp test...")
    
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--user-data-dir=./chrome_data")
    
    # Initialize Chrome driver
    from selenium.webdriver.chrome.service import Service
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    wait = WebDriverWait(driver, 30)
    
    try:
        # Open WhatsApp Web
        print("📱 Opening WhatsApp Web...")
        driver.get("https://web.whatsapp.com/")
        
        # Wait for user to scan QR code
        print("📷 Please scan the QR code with your phone...")
        print("⏳ Waiting for authentication...")
        
        # Wait for main interface to load (search box appears)
        search_box = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[aria-label="Search input textbox"]'))
        )
        print("✅ Authentication successful!")
        
        # Navigate to specific contact
        grandma_phone = "919886636043"
        print(f"💌 Opening chat with {grandma_phone}...")
        
        # Use direct WhatsApp URL
        chat_url = f"https://web.whatsapp.com/send?phone={grandma_phone}&text="
        driver.get(chat_url)
        
        # Wait for chat to open
        await asyncio.sleep(5)
        
        # Try different message input selectors
        message_selectors = [
            '[data-testid="conversation-compose-box-input"]',
            '[contenteditable="true"][data-tab="10"]',
            '[data-testid="message-composer"]',
            'div[contenteditable="true"][role="textbox"]'
        ]
        
        message_input = None
        for selector in message_selectors:
            try:
                message_input = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                print(f"✅ Found message input with selector: {selector}")
                break
            except:
                continue
                
        if not message_input:
            print("❌ Could not find message input box")
            return False
        
        # Send message
        print("📤 Sending 'Hi Ajji' message...")
        message_input.click()
        message_input.send_keys("Hi Ajji")
        message_input.send_keys(Keys.ENTER)
        
        print("✅ Message sent successfully!")
        await asyncio.sleep(3)
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    finally:
        print("🧹 Closing browser...")
        driver.quit()

if __name__ == "__main__":
    result = asyncio.run(send_simple_message())
    if result:
        print("🎉 Test completed successfully!")
    else:
        print("💥 Test failed!")