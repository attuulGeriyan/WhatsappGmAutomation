# Test Suite

This folder contains all test scripts for the WhatsApp Good Morning Bot.

## Test Scripts

### Core Functionality Tests
- **test_api_only.py** - FastAPI server testing without WhatsApp
- **test_scheduler.py** - Basic scheduler functionality 
- **test_schedule_config.py** - Schedule configuration testing

### WhatsApp Integration Tests  
- **test_message_debug.py** - Debug message retrieval issues
- **test_fixed_retrieval.py** - Test fixed message retrieval with updated selectors
- **test_image_send.py** - Basic image sending test
- **test_image_simple.py** - Simple image generation and sending

### "Another One" Feature Tests
- **test_another_one.py** - Basic "another one" detection testing
- **test_another_one_detailed.py** - Detailed "another one" workflow testing
- **test_daily_limits.py** - Daily limits and rate limiting tests

### Fixes and Debugging
- **fix_message_retrieval.py** - Contains the CSS selector fixes for WhatsApp Web message retrieval

## Running Tests

From the project root directory:

```bash
# Activate virtual environment
source venv/bin/activate

# Run individual tests
python tests/test_api_only.py
python tests/test_fixed_retrieval.py

# For WhatsApp tests (requires authentication)
python tests/test_message_debug.py
```

## Notes

- WhatsApp integration tests require QR code scanning for authentication
- Some tests may conflict if run simultaneously due to Chrome user data directory usage
- Always run tests from the project root directory to ensure proper imports