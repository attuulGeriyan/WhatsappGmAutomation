# 🌅 WhatsApp Good Morning Bot

An AI-powered WhatsApp bot that sends beautiful, personalized good morning images with inspirational quotes to your grandma every day at 7 AM. Features smart "another one" detection for additional images on request!

## ✨ Features

### 🎨 **AI-Generated Images**
- Fresh, unique images every day using free AI generation
- Beautiful text overlay with "Good Morning" messages
- Inspirational quotes from multiple APIs
- Professional typography with shadows and effects
- Multiple fallback systems ensure 100% reliability

### 🤖 **Smart Message Detection**
- Detects "another one", "one more", "send another" requests
- Case-insensitive pattern matching
- Daily limits (configurable, default: 3 additional images)
- Natural response delays to avoid seeming robotic
- Thanks message detection to stop additional sending

### ⏰ **Reliable Scheduling**
- Daily scheduled messages at your chosen time
- Timezone-aware scheduling
- Background message monitoring
- Automatic reconnection and error recovery
- Test mode for development (hourly messages)

### 📊 **Monitoring & Control**
- Beautiful web dashboard at `http://localhost:8000/dashboard`
- REST API for status, testing, and statistics
- Daily, weekly, and custom period reports
- Real-time job status and history
- Comprehensive logging system

### 🚀 **Easy Deployment**
- One-click Railway deployment
- Local development support
- Session persistence (scan QR once)
- Automatic dependency management
- Environment-based configuration

## 🚀 Quick Start

### 1. **Setup Environment**
```bash
# Clone or download the project
cd WhatsappGmAutomation

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run setup
python setup.py
```

### 2. **Configure Environment**
Edit the `.env` file with your details:
```env
# Phone numbers (include country code, no +)
GRANDMA_PHONE=919876543210
YOUR_PHONE=919876543211

# Scheduling
SEND_TIME=07:00
TIMEZONE=Asia/Kolkata

# Features
MAX_ADDITIONAL_IMAGES=3
RESPONSE_DELAY=3
```

### 3. **Run the Bot**
```bash
# Start the bot
python -m app.main

# Or for development with auto-reload
uvicorn app.main:app --reload --port 8000
```

### 4. **Setup WhatsApp**
1. Visit `http://localhost:8000/dashboard`
2. Scan the QR code with WhatsApp (only needed once)
3. Bot will automatically start monitoring and scheduling

## 📱 How It Works

### **Daily Schedule**
- **7:00 AM**: Bot automatically generates and sends a beautiful good morning image
- **All Day**: Monitors messages from grandma for "another one" requests
- **2:00 AM**: Daily cleanup of old files and logs
- **Weekly**: Statistics reports

### **"Another One" Detection**
When grandma sends messages like:
- "another one please"
- "send another pic" 
- "one more"
- "another image"

The bot will:
1. Wait 3 seconds (natural delay)
2. Generate a new unique image with different quote
3. Send with sweet caption: "Here's another one for you! 😊"
4. Track daily limits (max 3 additional by default)
5. Send polite limit message when daily max reached

## 🌐 Web Dashboard

Visit `http://localhost:8000/dashboard` for:

- **Real-time Status**: Bot status, WhatsApp connection, monitoring
- **Today's Activity**: Images sent, additional requests, statistics
- **Quick Actions**: Send test message, view logs, refresh status
- **Auto-refresh**: Updates every 30 seconds

## 🛠 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/status` | GET | Comprehensive bot status |
| `/send-test` | POST | Send test good morning |
| `/stats?days=7` | GET | Statistics for N days |
| `/logs?lines=50` | GET | Recent log entries |
| `/dashboard` | GET | Web dashboard |
| `/docs` | GET | Interactive API docs |

## ⚙️ Configuration Options

### Environment Variables
```env
# Required
GRANDMA_PHONE=919876543210    # Grandma's WhatsApp number
YOUR_PHONE=919876543211       # Your number for notifications

# Scheduling
SEND_TIME=07:00               # Daily send time (HH:MM)
TIMEZONE=Asia/Kolkata         # Timezone for scheduling

# Features  
MAX_ADDITIONAL_IMAGES=3       # Max "another one" per day
RESPONSE_DELAY=3              # Delay before additional image (seconds)

# Development
DEBUG=false                   # Enable debug logging
TEST_MODE=false               # Hourly sends for testing
HEADLESS=true                 # Run browser in headless mode
```

## 🚀 Railway Deployment

### 1. **Prepare for Deployment**
```bash
# Ensure all files are ready
git init
git add .
git commit -m "Initial commit"
```

### 2. **Deploy to Railway**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up
```

### 3. **Configure Environment**
In Railway dashboard:
1. Go to Variables tab
2. Add all environment variables from `.env`
3. Set `ENVIRONMENT=production`

### 4. **Setup WhatsApp (One-time)**
1. Check Railway logs: `railway logs`
2. Look for WhatsApp Web URL in logs
3. Visit the URL and scan QR code
4. Session will persist automatically

## 📊 Monitoring & Maintenance

### **Daily Monitoring**
- Bot sends status notifications to your phone
- Web dashboard shows real-time status
- Automatic error recovery and reconnection

### **Weekly Reports**
Every Sunday at 9 PM, you'll receive:
```
📊 Weekly Bot Report:
🎯 Images sent: 12
➕ Additional images: 8  
🔄 "Another one" requests: 10
📅 Active days: 7/7

Keep spreading joy! ❤️
```

### **Maintenance Tasks**
- **Daily 2 AM**: Cleanup old files, logs, cached images
- **Every 30 minutes**: Status check and auto-recovery
- **Auto-cleanup**: Keeps last 7 days of images, 30 days of stats

## 🎨 AI Image Generation

### **Sources Used (All Free)**
1. **Pollinations AI**: Primary AI image generation
2. **Picsum + Theming**: Smart fallback with daily seeds
3. **Unsplash Source**: High-quality nature/morning images
4. **Gradient Fallback**: Always works, creates simple backgrounds

### **Quote Sources**
1. **ZenQuotes API**: Daily inspirational quotes
2. **Quotable API**: Motivational quotes by category
3. **Built-in Fallbacks**: 20+ good morning quotes

### **Image Features**
- **Size**: 800x600 pixels (optimal for WhatsApp)
- **Text Overlay**: Large "Good Morning" title
- **Quote Display**: Wrapped text with proper typography
- **Author Attribution**: Quote source at bottom
- **Visual Effects**: Text shadows, semi-transparent overlay
- **Daily Caching**: Generate once, reuse for multiple sends

## 🧪 Testing & Development

### **Test Mode**
Set `TEST_MODE=true` in `.env`:
- Sends messages every hour instead of daily
- Uses "TEST MODE" prefix in logs
- Same functionality, faster testing

### **Manual Testing**
```bash
# Send test message
curl -X POST http://localhost:8000/send-test

# Check status
curl http://localhost:8000/status

# View statistics
curl http://localhost:8000/stats?days=7
```

### **Local Development**
```bash
# Run with auto-reload
uvicorn app.main:app --reload --port 8000

# Check logs
tail -f logs/whatsapp_bot.log

# Test individual components
python -c "from app.config import test_config; test_config()"
python -c "from app.image_service import test_image_service; test_image_service()"
```

## 🛡️ Security & Privacy

- **No API Keys Required**: Uses only free, public APIs
- **Local Session Storage**: WhatsApp session stored locally
- **No Message Logging**: Doesn't store message content
- **Environment Variables**: Sensitive data in .env (not committed)
- **Headless Operation**: Runs without GUI in production

## ⚠️ Troubleshooting

### **Common Issues**

#### **WhatsApp Connection Lost**
```bash
# Check logs
tail -f logs/whatsapp_bot.log

# Restart bot (will auto-reconnect)
python -m app.main
```

#### **QR Code Expired**
- Delete `sessions/whatsapp_session.pkl`
- Restart bot and scan new QR code

#### **Images Not Generating**
- Check internet connection
- Bot will use fallback images automatically
- Monitor logs for specific API failures

#### **"Another One" Not Working**
- Check message monitoring logs
- Verify case-insensitive patterns
- Check daily limits in dashboard

### **Log Locations**
- **Application Logs**: `logs/whatsapp_bot.log`
- **Error Logs**: Stderr in console/Railway logs
- **Access Logs**: Built into FastAPI

### **Reset Everything**
```bash
# Clean slate restart
rm -rf sessions/ cache/ logs/
python setup.py
python -m app.main
```

## 🎯 Customization

### **Add Custom Quotes**
Edit `app/image_service.py`, add to `fallback_quotes`:
```python
fallback_quotes = [
    {"text": "Your custom quote here", "author": "You"},
    # ... existing quotes
]
```

### **Modify Detection Patterns**
Edit `app/message_monitor.py`, update `another_one_patterns`:
```python
self.another_one_patterns = [
    r'\banother\s+one\b',
    r'\byour\s+custom\s+pattern\b',  # Add your patterns
    # ... existing patterns
]
```

### **Change Scheduling**
Modify `app/scheduler.py` in `_schedule_jobs()` method for different timing.

## 📝 License & Credits

This project is open source and available under the MIT License.

### **Technologies Used**
- **FastAPI**: Modern Python web framework
- **Selenium**: Web automation for WhatsApp
- **APScheduler**: Background job scheduling  
- **PIL (Pillow)**: Image processing and text overlay
- **Pydantic**: Data validation and settings
- **Uvicorn**: ASGI server

### **Free APIs Used**
- **Pollinations AI**: AI image generation
- **ZenQuotes**: Daily inspirational quotes
- **Quotable**: Categorized quote database
- **Picsum**: Placeholder/themed images
- **Unsplash Source**: High-quality stock photos

---

## 🤗 Support

Having issues or want to contribute?

1. **Check the logs** first: `logs/whatsapp_bot.log`
2. **Visit the dashboard**: `http://localhost:8000/dashboard`
3. **Test the API**: `http://localhost:8000/docs`

**Made with ❤️ to spread daily joy and connect families!**

---

*Start your day with AI-generated inspiration! 🌅✨*