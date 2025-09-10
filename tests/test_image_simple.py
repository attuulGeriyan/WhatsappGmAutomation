#!/usr/bin/env python3
"""
Simple image test using the same approach that worked for text messages
"""
import asyncio
import time
import sys
sys.path.append('.')

from app.image_service import ImageService
from app.config import get_settings
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

async def test_image_simple():
    print("🎨 Testing image generation and sending...")
    
    # Generate image first
    print("📸 Generating image with inspirational quote...")
    image_service = ImageService()
    image_data = await image_service.generate_daily_image()
    
    if not image_data:
        print("❌ Failed to generate image")
        return False
    
    print(f"✅ Image generated successfully! ({len(image_data)} bytes)")
    
    # Save image to temporary file with absolute path
    import os
    temp_image_path = os.path.abspath("./temp_image.jpg")
    with open(temp_image_path, 'wb') as f:
        f.write(image_data)
    print(f"💾 Image saved to {temp_image_path}")
    
    # Setup Chrome
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--user-data-dir=./chrome_data")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    wait = WebDriverWait(driver, 30)
    
    try:
        # Open WhatsApp Web
        print("📱 Opening WhatsApp Web...")
        driver.get("https://web.whatsapp.com/")
        
        # Wait for authentication (should be already logged in)
        try:
            search_box = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[aria-label="Search input textbox"]'))
            )
            print("✅ Already authenticated!")
        except:
            print("📷 Please scan QR code if needed...")
            search_box = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[aria-label="Search input textbox"]'))
            )
            print("✅ Authentication successful!")
        
        # Navigate to grandma's chat
        settings = get_settings()
        grandma_phone = settings.grandma_phone
        print(f"💌 Opening chat with {grandma_phone}...")
        
        chat_url = f"https://web.whatsapp.com/send?phone={grandma_phone}&text="
        driver.get(chat_url)
        await asyncio.sleep(5)
        
        # Find attachment button - try multiple selectors
        print("📎 Looking for attachment button...")
        attachment_selectors = [
            '[data-testid="clip"]',
            '[data-testid="attach-media"]', 
            '[aria-label="Attach"]',
            'button[aria-label="Attach"]',
            '[title="Attach"]',
            'span[data-testid="clip"]'
        ]
        
        attachment_button = None
        for selector in attachment_selectors:
            try:
                attachment_button = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                print(f"✅ Found attachment button with: {selector}")
                break
            except:
                continue
                
        if not attachment_button:
            print("❌ Could not find attachment button")
            return False
        attachment_button.click()
        print("✅ Attachment menu opened")
        
        # Wait and click photo/video option
        await asyncio.sleep(2)
        photo_input = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[accept*="image"]'))
        )
        print("📸 Found photo input")
        
        # Upload image
        photo_input.send_keys(temp_image_path)
        print("📤 Image uploaded")
        
        # Add caption
        await asyncio.sleep(3)
        try:
            caption_box = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="image-caption-input"], div[contenteditable="true"][data-testid="caption-input"]'))
            )
            caption_box.send_keys("Good morning Ajji! Hope you have a wonderful day! 💕")
            print("✅ Caption added")
        except:
            print("⚠️ Could not add caption")
        
        # Send image - try multiple send button selectors
        await asyncio.sleep(2)
        send_selectors = [
            '[data-testid="send"]',
            'button[data-testid="send"]',
            'span[data-testid="send"]',
            '[aria-label="Send"]',
            'button[aria-label="Send"]'
        ]
        
        send_button = None
        for selector in send_selectors:
            try:
                send_button = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                print(f"✅ Found send button with: {selector}")
                break
            except:
                continue
                
        if not send_button:
            print("❌ Could not find send button")
            return False
        send_button.click()
        print("📤 Send button clicked")
        
        # Wait for send
        await asyncio.sleep(5)
        print("✅ Image sent successfully!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        print("🧹 Closing browser...")
        driver.quit()
        
        # Cleanup temp file
        import os
        if os.path.exists(temp_image_path):
            os.remove(temp_image_path)
            print("🗑️ Temp image file cleaned up")

if __name__ == "__main__":
    result = asyncio.run(test_image_simple())
    if result:
        print("🎉 Image test completed successfully!")
    else:
        print("💥 Image test failed!")