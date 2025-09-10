#!/usr/bin/env python3
"""
Quick test script to send a message to grandma
"""
import asyncio
import sys
sys.path.append('.')

from app.whatsapp_client import WhatsAppClient
from app.config import get_settings

async def send_hi_ajji():
    """Send a simple 'Hi Ajji' message to grandma"""
    print("🚀 Starting message send test...")
    
    # Initialize WhatsApp client
    client = WhatsAppClient()
    
    try:
        # Initialize the client
        print("📱 Initializing WhatsApp client...")
        if not await client.initialize():
            print("❌ Failed to initialize WhatsApp client")
            return False
        
        # Get settings for grandma's phone number
        settings = get_settings()
        grandma_phone = settings.grandma_phone
        
        print(f"💌 Sending 'Hi Ajji' message to {grandma_phone}...")
        
        # Send the message
        success = await client.send_message_to_contact(grandma_phone, "Hi Ajji")
        
        if success:
            print("✅ Message sent successfully!")
            return True
        else:
            print("❌ Failed to send message")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    finally:
        # Cleanup
        await client.cleanup()
        print("🧹 Cleanup completed")

if __name__ == "__main__":
    print("📨 Testing message sending to grandma...")
    result = asyncio.run(send_hi_ajji())
    if result:
        print("🎉 Test completed successfully!")
    else:
        print("💥 Test failed!")