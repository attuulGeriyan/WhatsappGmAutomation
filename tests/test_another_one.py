#!/usr/bin/env python3
"""
Test "another one" detection functionality
"""
import sys
import re
sys.path.append('.')

from app.message_monitor import MessageMonitor
from datetime import datetime

def test_pattern_matching():
    print("🔍 Testing 'another one' pattern matching...")
    
    # Define patterns directly (copied from MessageMonitor)
    another_one_patterns = [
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
    
    thanks_patterns = [
        r'\bthank\s*you\b',
        r'\bthanks\b',
        r'\bthx\b',
        r'\bgood\b',
        r'\bnice\b',
        r'\bbeautiful\b',
        r'\blovely\b',
        r'\bwonderful\b',
    ]
    
    print(f"📝 Testing {len(another_one_patterns)} 'another one' patterns:")
    for pattern in another_one_patterns:
        print(f"   - {pattern}")
    
    print(f"\n📝 Testing {len(thanks_patterns)} 'thanks' patterns:")
    for pattern in thanks_patterns:
        print(f"   - {pattern}")
    
    # Test messages that should trigger "another one"
    another_one_test_messages = [
        "another one",
        "Another One",
        "ANOTHER ONE",
        "one more",
        "One more please",
        "more please",
        "more pic",
        "more image", 
        "another pic",
        "another image",
        "send another",
        "send more",
        "one more please",
        "another please",
        "Can you send another one?",
        "I'd like one more please",
        "Send me more pics",
        "Another image please",
    ]
    
    # Test messages that should trigger "thanks" (stop sending)
    thanks_test_messages = [
        "thank you",
        "Thanks",
        "THX",
        "good",
        "nice",
        "beautiful",
        "lovely", 
        "wonderful",
        "Thank you so much",
        "That's beautiful",
        "Very nice image",
        "Lovely picture",
    ]
    
    # Test messages that should not match either
    neutral_test_messages = [
        "hello",
        "good morning",
        "how are you",
        "what's up",
        "okay",
        "sure",
        "yes",
        "no",
        "maybe",
        "I love you",
    ]
    
    print("\n🧪 Testing 'another one' detection:")
    another_one_passed = 0
    for message in another_one_test_messages:
        detected_type = classify_message(message, another_one_patterns, thanks_patterns)
        result = "✅" if detected_type == "another_one" else "❌"
        print(f"   {result} '{message}' -> {detected_type}")
        if detected_type == "another_one":
            another_one_passed += 1
    
    print(f"\n📊 'Another one' detection: {another_one_passed}/{len(another_one_test_messages)} passed")
    
    print("\n🧪 Testing 'thanks' detection:")
    thanks_passed = 0
    for message in thanks_test_messages:
        detected_type = classify_message(message, another_one_patterns, thanks_patterns)
        result = "✅" if detected_type == "thanks" else "❌"
        print(f"   {result} '{message}' -> {detected_type}")
        if detected_type == "thanks":
            thanks_passed += 1
    
    print(f"\n📊 'Thanks' detection: {thanks_passed}/{len(thanks_test_messages)} passed")
    
    print("\n🧪 Testing neutral messages (should not match):")
    neutral_passed = 0
    for message in neutral_test_messages:
        detected_type = classify_message(message, another_one_patterns, thanks_patterns)
        result = "✅" if detected_type == "unknown" else "❌"
        print(f"   {result} '{message}' -> {detected_type}")
        if detected_type == "unknown":
            neutral_passed += 1
    
    print(f"\n📊 Neutral message detection: {neutral_passed}/{len(neutral_test_messages)} passed")
    
    # Overall results
    total_tests = len(another_one_test_messages) + len(thanks_test_messages) + len(neutral_test_messages)
    total_passed = another_one_passed + thanks_passed + neutral_passed
    
    print(f"\n🎯 Overall Results: {total_passed}/{total_tests} tests passed")
    
    return total_passed == total_tests

def classify_message(message_text: str, another_one_patterns: list, thanks_patterns: list) -> str:
    """Classify message type based on patterns (mimics the real logic)"""
    message_lower = message_text.lower()
    
    # Check for "another one" patterns
    for pattern in another_one_patterns:
        if re.search(pattern, message_lower, re.IGNORECASE):
            return "another_one"
    
    # Check for "thanks" patterns
    for pattern in thanks_patterns:
        if re.search(pattern, message_lower, re.IGNORECASE):
            return "thanks"
    
    return "unknown"

if __name__ == "__main__":
    print("🤖 Testing 'Another One' Detection Functionality")
    result = test_pattern_matching()
    if result:
        print("🎉 All pattern tests passed!")
    else:
        print("💥 Some pattern tests failed!")