#!/usr/bin/env python3
"""
Debug script to test message retrieval from WhatsApp chat
"""
import sys
import asyncio
sys.path.append('.')

from app.whatsapp_client import WhatsAppClient
from app.config import get_settings, setup_logging

async def debug_message_retrieval():
    """Debug message retrieval to understand why messages aren't being processed"""
    print("🔍 Debugging Message Retrieval...")
    print("=" * 50)
    
    setup_logging()
    settings = get_settings()
    
    try:
        # Initialize WhatsApp client
        print("📱 Initializing WhatsApp client...")
        client = WhatsAppClient()
        
        # Initialize (should restore existing session)
        await client.initialize()
        
        if not client.is_authenticated:
            print("❌ Not authenticated!")
            return
        
        print("✅ WhatsApp authenticated successfully")
        
        # Test message retrieval
        print(f"\n📨 Testing message retrieval from {settings.grandma_phone}...")
        messages = await client.get_recent_messages(settings.grandma_phone, limit=10)
        
        print(f"\n📊 Retrieved {len(messages)} messages:")
        print("-" * 30)
        
        if not messages:
            print("⚠️  No messages retrieved!")
            print("\nPossible issues:")
            print("1. CSS selectors may have changed")
            print("2. Chat not loading properly") 
            print("3. Message elements not found")
            
            # Let's debug the selectors
            print("\n🔍 Debugging WhatsApp Web selectors...")
            
            # Check if we can find message containers
            try:
                from selenium.webdriver.common.by import By
                message_containers = client.driver.find_elements(By.CSS_SELECTOR, '[data-testid="msg-container"]')
                print(f"Found {len(message_containers)} message containers")
                
                # Try alternative selectors
                alt_selectors = [
                    '[data-testid="msg"]',
                    '.message-in, .message-out',
                    '[data-testid="conversation-panel-messages"] > div',
                    '.copyable-text'
                ]
                
                for selector in alt_selectors:
                    try:
                        elements = client.driver.find_elements(By.CSS_SELECTOR, selector)
                        print(f"Selector '{selector}': {len(elements)} elements")
                    except Exception as e:
                        print(f"Selector '{selector}': Error - {e}")
                        
            except Exception as e:
                print(f"Error debugging selectors: {e}")
            
        else:
            for i, msg in enumerate(messages, 1):
                print(f"Message {i}:")
                print(f"  📝 Text: '{msg.get('text', 'NO TEXT')}'")
                print(f"  📥 Incoming: {msg.get('is_incoming', False)}")
                print(f"  📤 Outgoing: {msg.get('is_outgoing', False)}")
                print(f"  ⏰ Timestamp: {msg.get('timestamp', 'NO TIMESTAMP')}")
                print()
                
                # Test the message classification
                if msg.get('is_incoming') and msg.get('text'):
                    from app.message_monitor import MessageMonitor
                    # Create a temporary monitor to test classification
                    temp_monitor = MessageMonitor(client, None)
                    msg_type = temp_monitor._classify_message(msg.get('text'))
                    print(f"  🔍 Classification: {msg_type}")
                print()
        
        # Keep browser open for manual inspection
        print("\n⏳ Keeping browser open for 30 seconds for manual inspection...")
        print("You can manually check the WhatsApp Web interface now.")
        await asyncio.sleep(30)
        
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        try:
            await client.close()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(debug_message_retrieval())