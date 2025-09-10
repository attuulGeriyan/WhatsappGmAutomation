#!/usr/bin/env python3
"""
Test script to generate and send image to grandma
"""
import asyncio
import sys
sys.path.append('.')

from app.whatsapp_client import WhatsAppClient
from app.image_service import ImageService
from app.config import get_settings

async def test_image_send():
    print("🎨 Testing image generation and sending to grandma...")
    
    # Initialize services
    image_service = ImageService()
    client = WhatsAppClient()
    settings = get_settings()
    
    try:
        # Generate image with quote
        print("📸 Generating image with inspirational quote...")
        image_data = await image_service.generate_daily_image()
        
        if not image_data:
            print("❌ Failed to generate image")
            return False
        
        print(f"✅ Image generated successfully! ({len(image_data)} bytes)")
        
        # Initialize WhatsApp client
        print("📱 Initializing WhatsApp client...")
        if not await client.initialize():
            print("❌ Failed to initialize WhatsApp client")
            return False
        
        # Send image to grandma
        print(f"📤 Sending image to {settings.grandma_phone}...")
        success = await client.send_image_to_contact(
            settings.grandma_phone, 
            image_data, 
            "Good morning Ajji! Hope you have a wonderful day! 💕"
        )
        
        if success:
            print("✅ Image sent successfully!")
            return True
        else:
            print("❌ Failed to send image")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        await client.cleanup()
        print("🧹 Cleanup completed")

if __name__ == "__main__":
    print("🖼️ Testing image sending to grandma...")
    result = asyncio.run(test_image_send())
    if result:
        print("🎉 Image test completed successfully!")
    else:
        print("💥 Image test failed!")