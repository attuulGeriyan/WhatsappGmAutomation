# Claude Code Development Guide

This file contains important information for Claude Code when working with this WhatsApp Good Morning Bot project.

## Project Overview

This is a WhatsApp automation bot built with Python that:
- Sends daily good morning images with AI-generated content and inspirational quotes
- Monitors messages for "another one" requests and responds with additional images
- Uses FastAPI for web interface and monitoring
- Deploys to Railway.app for free hosting

## Key Commands

### Development
```bash
# Start the bot locally
python -m app.main

# Run with auto-reload for development
uvicorn app.main:app --reload --port 8000

# Run setup script
python setup.py

# Activate virtual environment
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

### Testing
```bash
# Test configuration
python -c "from app.config import setup_logging, validate_environment; setup_logging(); validate_environment()"

# Send test message via API
curl -X POST http://localhost:8000/send-test

# Check bot status
curl http://localhost:8000/status

# View dashboard
open http://localhost:8000/dashboard
```

### Deployment
```bash
# Deploy to Railway
railway login
railway init
railway up

# View Railway logs
railway logs

# Link to existing Railway project
railway link [project-id]
```

## Important File Locations

### Core Application Files
- `app/main.py` - FastAPI application entry point
- `app/config.py` - Configuration and environment management
- `app/whatsapp_client.py` - WhatsApp Web automation with Selenium
- `app/image_service.py` - AI image generation and text overlay
- `app/message_monitor.py` - "Another one" detection and statistics
- `app/scheduler.py` - APScheduler for daily tasks

### Configuration Files
- `.env` - Environment variables (created from .env.template)
- `.env.template` - Environment variables template
- `requirements.txt` - Python dependencies
- `railway.json` - Railway deployment configuration
- `nixpacks.toml` - Build configuration for Railway

### Runtime Directories
- `sessions/` - WhatsApp session data (preserves login)
- `cache/` - Cached images and temporary files  
- `logs/` - Application log files

## Environment Variables

### Required
- `GRANDMA_PHONE` - Grandmother's WhatsApp number (with country code, no +)
- `YOUR_PHONE` - Your WhatsApp number for notifications

### Optional
- `SEND_TIME` - Daily send time in HH:MM format (default: 07:00)
- `TIMEZONE` - Timezone for scheduling (default: Asia/Kolkata)
- `MAX_ADDITIONAL_IMAGES` - Max "another one" requests per day (default: 3)
- `RESPONSE_DELAY` - Delay before additional image in seconds (default: 3)
- `DEBUG` - Enable debug logging (default: false)
- `TEST_MODE` - Hourly sends for testing (default: false)
- `HEADLESS` - Run Chrome headless (default: true)

## Common Development Tasks

### Adding New Quote Sources
Edit `app/image_service.py` and add to `quote_apis` list or `fallback_quotes`.

### Modifying "Another One" Detection
Edit `app/message_monitor.py` and update `another_one_patterns` list with new regex patterns.

### Changing Schedule
Modify `app/scheduler.py` in the `_schedule_jobs()` method.

### Adding New API Endpoints
Add to `app/main.py` following FastAPI patterns with proper error handling.

## Testing Strategy

### Local Testing
1. Set `TEST_MODE=true` in .env for hourly messages
2. Use `/send-test` endpoint for immediate testing
3. Monitor dashboard at `http://localhost:8000/dashboard`
4. Check logs at `logs/whatsapp_bot.log`

### Production Testing
1. Deploy to Railway with proper environment variables
2. Scan QR code once via Railway logs
3. Monitor via Railway logs and status endpoints
4. Use webhook or status notifications

## Troubleshooting Commands

### WhatsApp Connection Issues
```bash
# Remove session and re-scan QR
rm -rf sessions/whatsapp_session.pkl

# Check Chrome driver
python -c "from selenium import webdriver; from webdriver_manager.chrome import ChromeDriverManager; print(ChromeDriverManager().install())"
```

### Dependency Issues
```bash
# Reinstall all dependencies
pip uninstall -r requirements.txt -y
pip install -r requirements.txt

# Check specific imports
python -c "import fastapi, selenium, apscheduler, PIL; print('All imports OK')"
```

### Railway Deployment Issues
```bash
# Check Railway status
railway status

# View build logs
railway logs --deployment

# Check environment variables
railway variables
```

## Development Workflow

1. **Make changes** to Python files
2. **Test locally** with `python -m app.main`
3. **Check dashboard** at localhost:8000
4. **Run tests** via API endpoints
5. **Deploy to Railway** with `railway up`
6. **Monitor production** via Railway logs

## Code Quality

### Lint and Format
```bash
# The project doesn't currently include linting config
# Add these when making improvements:
# pip install black flake8 mypy
# black app/
# flake8 app/
# mypy app/
```

### Testing
```bash
# Manual testing of components
python -m app.config
python -m app.image_service  
python -m app.whatsapp_client
```

## Production Considerations

### Railway Environment
- Set `ENVIRONMENT=production`
- Set `HEADLESS=true`
- All phone numbers with country codes
- Monitor Railway resource usage

### Security
- Never commit .env file
- Use environment variables for secrets
- WhatsApp session data is local only
- No message content is permanently stored

## API Endpoints Reference

- `GET /` - Health check
- `GET /status` - Bot status and statistics
- `POST /send-test` - Manual test message
- `GET /stats?days=N` - Statistics for N days
- `GET /logs?lines=N` - Recent log entries
- `GET /dashboard` - Web dashboard
- `GET /docs` - Interactive API documentation

## Architecture Notes

### Component Dependencies
```
main.py -> scheduler.py -> [whatsapp_client.py, message_monitor.py, image_service.py]
message_monitor.py -> [whatsapp_client.py, image_service.py]
All components -> config.py
```

### Data Flow
1. Scheduler triggers daily job
2. Image service generates AI image with quote
3. WhatsApp client sends image to grandma
4. Message monitor watches for "another one" requests
5. On request: Image service generates new image -> WhatsApp client sends
6. Statistics tracked throughout

### External Dependencies
- **Pollinations AI** - Free AI image generation
- **ZenQuotes API** - Daily inspirational quotes  
- **Quotable API** - Categorized quotes
- **WhatsApp Web** - Message sending platform
- **Railway.app** - Free hosting platform

## Performance Notes

- Images cached daily to avoid regeneration
- Session persistence prevents repeated QR scanning
- Background jobs prevent blocking main thread
- Fallback systems ensure reliability
- Auto-cleanup prevents disk space issues

## Future Improvements

Potential enhancements to consider:
- Unit tests with pytest
- Docker containerization  
- Multiple recipient support
- Custom message templates
- Image category selection
- Backup notification channels
- Database integration for statistics
- Admin web interface improvements