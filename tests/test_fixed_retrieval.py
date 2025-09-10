#!/usr/bin/env python3
"""
Quick test of the fixed message retrieval
"""
import sys
import asyncio
sys.path.append('.')

from app.whatsapp_client import WhatsAppClient
from app.config import get_settings, setup_logging

async def test_fixed_message_retrieval():
    """Test the fixed message retrieval"""
    print("🔧 Testing Fixed Message Retrieval...")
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
        
        # Test message retrieval with fixed selectors
        print(f"\n📨 Testing FIXED message retrieval from {settings.grandma_phone}...")
        messages = await client.get_recent_messages(settings.grandma_phone, limit=5)
        
        print(f"\n📊 Retrieved {len(messages)} messages:")
        print("-" * 40)
        
        if messages:
            print("🎉 SUCCESS! Messages retrieved with fixed selectors!")
            for i, msg in enumerate(messages, 1):
                print(f"\nMessage {i}:")
                print(f"  📝 Text: '{msg.get('text', 'NO TEXT')}'")
                print(f"  📥 Incoming: {msg.get('is_incoming', False)}")
                print(f"  📤 Outgoing: {msg.get('is_outgoing', False)}")
                print(f"  ⏰ Timestamp: {msg.get('timestamp', 'NO TIMESTAMP')}")
                
                # Test "another one" classification
                if msg.get('is_incoming') and msg.get('text'):
                    from app.message_monitor import MessageMonitor
                    temp_monitor = MessageMonitor(client, None)
                    msg_type = temp_monitor._classify_message(msg.get('text'))
                    print(f"  🔍 Classification: {msg_type}")
                    
                    if msg_type == "another_one":
                        print(f"  🎯 DETECTED 'ANOTHER ONE' REQUEST!")
        else:
            print("⚠️  Still no messages retrieved - may need more fixes")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        try:
            await client.close()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(test_fixed_message_retrieval())