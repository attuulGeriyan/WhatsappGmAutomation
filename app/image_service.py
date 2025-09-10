"""
AI-powered image generation service for WhatsApp Good Morning Bot
Generates fresh good morning images with quotes and text overlay daily
"""
import requests
import random
import io
import base64
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from PIL import Image, ImageDraw, ImageFont
import textwrap
import logging
try:
    from .config import get_settings
except ImportError:
    from config import get_settings

logger = logging.getLogger(__name__)

class ImageService:
    """Service for generating AI-powered good morning images with quotes"""
    
    def __init__(self):
        self.settings = get_settings()
        self.cache_dir = Path("cache/images")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Quote APIs (multiple for redundancy)
        self.quote_apis = [
            "https://zenquotes.io/api/today",  # Daily quote
            "https://api.quotable.io/random?tags=inspirational",  # Random inspirational
            "https://api.quotable.io/random?tags=motivational",   # Random motivational
        ]
        
        # Good morning themes for AI generation
        self.morning_themes = [
            "beautiful sunrise over mountains", "peaceful morning garden with flowers",
            "golden sunlight through trees", "morning coffee and newspaper",
            "dewdrops on fresh grass", "colorful flowers in morning light",
            "calm lake reflection at dawn", "birds flying in morning sky",
            "mountain peak with morning mist", "beach sunrise with gentle waves",
            "butterfly on morning flowers", "peaceful forest morning scene",
            "golden wheat field at sunrise", "morning tea in garden setting"
        ]
        
        # Good morning text variations
        self.good_morning_texts = [
            "Good Morning!", "Rise & Shine!", "Good Morning Grandma!",
            "Have a Beautiful Day!", "Morning Blessings!", "Start Fresh Today!",
            "Good Morning Dear!", "Sunshine & Smiles!", "New Day, New Hopes!"
        ]
    
    async def generate_daily_image(self, date_str: str = None) -> Optional[bytes]:
        """Generate a fresh good morning image for the day"""
        try:
            if not date_str:
                date_str = date.today().isoformat()
            
            # Check cache first
            cache_file = self.cache_dir / f"gm_{date_str}.jpg"
            if cache_file.exists():
                logger.info(f"Using cached image for {date_str}")
                return cache_file.read_bytes()
            
            # Get inspirational quote
            quote_data = await self._get_daily_quote()
            if not quote_data:
                return await self._create_fallback_image(date_str)
            
            # Generate AI background image
            bg_image = await self._generate_background_image()
            if not bg_image:
                return await self._create_fallback_image(date_str)
            
            # Add text overlay
            final_image = await self._add_text_overlay(bg_image, quote_data)
            
            # Cache the result
            with open(cache_file, 'wb') as f:
                f.write(final_image)
            
            logger.info(f"Generated new AI image for {date_str}")
            return final_image
            
        except Exception as e:
            logger.error(f"Error generating daily image: {e}")
            return await self._create_fallback_image(date_str)
    
    async def _get_daily_quote(self) -> Optional[Dict[str, str]]:
        """Fetch inspirational quote from various APIs"""
        for api_url in self.quote_apis:
            try:
                response = requests.get(api_url, timeout=10)
                response.raise_for_status()
                data = response.json()
                
                if api_url.startswith("https://zenquotes.io"):
                    if data and len(data) > 0:
                        return {
                            "text": data[0]["q"],
                            "author": data[0]["a"]
                        }
                elif api_url.startswith("https://api.quotable.io"):
                    return {
                        "text": data["content"],
                        "author": data["author"]
                    }
                        
            except Exception as e:
                logger.warning(f"Failed to fetch quote from {api_url}: {e}")
                continue
        
        # Fallback quotes if APIs fail
        fallback_quotes = [
            {"text": "Every morning is a fresh beginning. Every day is the world made new.", "author": "Sarah Chauncey Woolsey"},
            {"text": "Rise up, start fresh, see the bright opportunity in each day.", "author": "Unknown"},
            {"text": "Each morning we are born again. What we do today matters most.", "author": "Buddha"},
            {"text": "Morning is an important time of day because how you spend your morning can often tell you what kind of day you are going to have.", "author": "Lemony Snicket"},
            {"text": "The morning was full of sunlight and hope.", "author": "Kate Chopin"}
        ]
        return random.choice(fallback_quotes)
    
    async def _generate_background_image(self) -> Optional[bytes]:
        """Generate AI background image using free APIs"""
        try:
            # Use a combination of theme and morning prompt
            theme = random.choice(self.morning_themes)
            prompt = f"beautiful {theme}, peaceful, warm lighting, high quality, inspirational background"
            
            # Try multiple free AI image generation services
            generators = [
                self._try_pollinations_ai,
                self._try_picsum_themed,
                self._try_unsplash_source
            ]
            
            for generator in generators:
                try:
                    image_data = await generator(prompt)
                    if image_data:
                        return image_data
                except Exception as e:
                    logger.warning(f"Generator failed: {e}")
                    continue
                    
            return None
            
        except Exception as e:
            logger.error(f"Error generating background image: {e}")
            return None
    
    async def _try_pollinations_ai(self, prompt: str) -> Optional[bytes]:
        """Try Pollinations AI (free AI image generation)"""
        try:
            url = "https://image.pollinations.ai/prompt/" + requests.utils.quote(prompt)
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.warning(f"Pollinations AI failed: {e}")
            return None
    
    async def _try_picsum_themed(self, prompt: str) -> Optional[bytes]:
        """Try themed Picsum images as backup"""
        try:
            # Extract key theme words for seed
            theme_words = ["sunrise", "flowers", "nature", "peaceful", "morning"]
            seed = next((word for word in theme_words if word in prompt.lower()), "morning")
            
            url = f"https://picsum.photos/seed/{seed}-{date.today().strftime('%Y%m%d')}/800/600"
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.warning(f"Picsum themed failed: {e}")
            return None
    
    async def _try_unsplash_source(self, prompt: str) -> Optional[bytes]:
        """Try Unsplash Source API as backup"""
        try:
            # Extract keywords for search
            keywords = ["morning", "sunrise", "nature", "peaceful"]
            keyword = random.choice(keywords)
            
            url = f"https://source.unsplash.com/800x600/?{keyword},morning"
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.warning(f"Unsplash source failed: {e}")
            return None
    
    async def _add_text_overlay(self, image_data: bytes, quote_data: Dict[str, str]) -> bytes:
        """Add good morning text and quote overlay to image"""
        try:
            # Open image
            image = Image.open(io.BytesIO(image_data))
            image = image.convert("RGB")
            
            # Ensure good size
            if image.size != (800, 600):
                image = image.resize((800, 600), Image.Resampling.LANCZOS)
            
            # Create drawing context
            draw = ImageDraw.Draw(image)
            
            # Add semi-transparent overlay for better text readability
            overlay = Image.new('RGBA', image.size, (0, 0, 0, 120))
            image = Image.alpha_composite(image.convert('RGBA'), overlay)
            draw = ImageDraw.Draw(image)
            
            # Load fonts (with fallbacks)
            try:
                title_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 48)
                quote_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
                author_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
            except:
                try:
                    title_font = ImageFont.truetype("arial.ttf", 48)
                    quote_font = ImageFont.truetype("arial.ttf", 28)
                    author_font = ImageFont.truetype("arial.ttf", 24)
                except:
                    title_font = ImageFont.load_default()
                    quote_font = ImageFont.load_default()
                    author_font = ImageFont.load_default()
            
            # Add Good Morning text at top
            gm_text = random.choice(self.good_morning_texts)
            text_bbox = draw.textbbox((0, 0), gm_text, font=title_font)
            text_width = text_bbox[2] - text_bbox[0]
            x = (image.size[0] - text_width) // 2
            y = 50
            
            # Add text shadow
            draw.text((x+2, y+2), gm_text, font=title_font, fill=(0, 0, 0, 180))
            draw.text((x, y), gm_text, font=title_font, fill=(255, 255, 255, 255))
            
            # Add quote in middle
            quote_text = quote_data["text"]
            if len(quote_text) > 100:
                quote_text = quote_text[:97] + "..."
            
            # Wrap text
            wrapped_quote = textwrap.fill(quote_text, width=35)
            lines = wrapped_quote.split('\n')
            
            total_height = len(lines) * 35
            start_y = (image.size[1] - total_height) // 2
            
            for i, line in enumerate(lines):
                line_bbox = draw.textbbox((0, 0), line, font=quote_font)
                line_width = line_bbox[2] - line_bbox[0]
                line_x = (image.size[0] - line_width) // 2
                line_y = start_y + i * 35
                
                # Add shadow
                draw.text((line_x+2, line_y+2), line, font=quote_font, fill=(0, 0, 0, 180))
                draw.text((line_x, line_y), line, font=quote_font, fill=(255, 255, 255, 255))
            
            # Add author at bottom
            author_text = f"— {quote_data['author']}"
            author_bbox = draw.textbbox((0, 0), author_text, font=author_font)
            author_width = author_bbox[2] - author_bbox[0]
            author_x = (image.size[0] - author_width) // 2
            author_y = image.size[1] - 80
            
            draw.text((author_x+2, author_y+2), author_text, font=author_font, fill=(0, 0, 0, 180))
            draw.text((author_x, author_y), author_text, font=author_font, fill=(255, 255, 255, 255))
            
            # Convert back to RGB and save to bytes
            final_image = image.convert("RGB")
            output = io.BytesIO()
            final_image.save(output, format="JPEG", quality=85)
            return output.getvalue()
            
        except Exception as e:
            logger.error(f"Error adding text overlay: {e}")
            raise
    
    async def _create_fallback_image(self, date_str: str) -> bytes:
        """Create a simple fallback image with gradient background"""
        try:
            # Create gradient background
            image = Image.new("RGB", (800, 600), (135, 206, 235))  # Sky blue
            draw = ImageDraw.Draw(image)
            
            # Create gradient effect
            for y in range(600):
                color_ratio = y / 600
                r = int(135 + (255 - 135) * color_ratio)
                g = int(206 + (220 - 206) * color_ratio)  
                b = int(235 + (255 - 235) * color_ratio)
                draw.line([(0, y), (800, y)], fill=(r, g, b))
            
            # Get fallback quote
            quote_data = {
                "text": "Every sunrise brings new hope and endless possibilities.",
                "author": "Unknown"
            }
            
            # Add text overlay
            return await self._add_text_overlay(
                io.BytesIO(image.tobytes()).getvalue(),
                quote_data
            )
            
        except Exception as e:
            logger.error(f"Error creating fallback image: {e}")
            # Return minimal image
            image = Image.new("RGB", (800, 600), (135, 206, 235))
            output = io.BytesIO()
            image.save(output, format="JPEG")
            return output.getvalue()
    
    async def get_additional_image(self, date_str: str = None) -> Optional[bytes]:
        """Generate additional image for 'another one' requests"""
        try:
            if not date_str:
                date_str = date.today().isoformat()
            
            # Generate with different theme/quote
            quote_data = await self._get_daily_quote()
            if not quote_data:
                quote_data = {
                    "text": "Make today amazing!",
                    "author": "Unknown"
                }
            
            # Use different theme
            theme = random.choice(self.morning_themes)
            prompt = f"inspiring {theme}, bright, cheerful, motivational background"
            
            bg_image = await self._generate_background_image()
            if not bg_image:
                return await self._create_fallback_image(date_str)
            
            return await self._add_text_overlay(bg_image, quote_data)
            
        except Exception as e:
            logger.error(f"Error generating additional image: {e}")
            return await self._create_fallback_image(date_str)
    
    def cleanup_old_cache(self, days_to_keep: int = 7):
        """Clean up old cached images"""
        try:
            cutoff_date = datetime.now().date()
            for file_path in self.cache_dir.glob("gm_*.jpg"):
                try:
                    date_str = file_path.stem.split("_", 1)[1]
                    file_date = datetime.fromisoformat(date_str).date()
                    if (cutoff_date - file_date).days > days_to_keep:
                        file_path.unlink()
                        logger.info(f"Cleaned up old cache file: {file_path.name}")
                except Exception:
                    continue
        except Exception as e:
            logger.warning(f"Error during cache cleanup: {e}")