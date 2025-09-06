"""
Improved BLIP-based screen analyzer with better prompting and preprocessing
"""

from transformers import BlipProcessor, BlipForConditionalGeneration, BlipForImageTextRetrieval
import torch
from PIL import Image, ImageEnhance, ImageOps
import io
import numpy as np
from typing import Dict, List, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Singleton instance to avoid reloading
_analyzer_instance = None

class ImprovedBLIPAnalyzer:
    """Enhanced BLIP analyzer with better screen understanding"""
    
    def __new__(cls):
        """Ensure only one instance exists (singleton pattern)"""
        global _analyzer_instance
        if _analyzer_instance is None:
            _analyzer_instance = super().__new__(cls)
        return _analyzer_instance
    
    def __init__(self):
        """Initialize BLIP models with optimizations"""
        # Skip initialization if already done
        if hasattr(self, 'model'):
            return
            
        try:
            logger.info("Loading BLIP models (one-time initialization)...")
            
            # Use base model for faster loading
            self.processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
            self.model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")
            
            # Move to GPU if available
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = self.model.to(self.device)
            self.model.eval()  # Set to evaluation mode
            
            logger.info(f"BLIP models loaded successfully on {self.device}")
            
        except Exception as e:
            logger.error(f"Failed to load BLIP models: {e}")
            raise
    
    def analyze_frame(self, image_bytes: bytes) -> Dict[str, Any]:
        """Analyze screen frame with improved BLIP processing"""
        try:
            # Load and preprocess image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Resize for better processing (BLIP works better with certain sizes)
            image = self._optimize_image_for_blip(image)
            
            # Generate multiple captions with different prompts
            captions = self._generate_multiple_captions(image)
            
            # Detect UI elements and content
            ui_elements = self._detect_ui_elements(image, captions)
            
            # Extract text-like regions
            text_snippets = self._extract_text_regions(image, captions)
            
            # Identify risks
            risk_flags = self._identify_risks(captions, text_snippets)
            
            # Combine captions into coherent summary
            summary = self._create_summary(captions, image)
            
            return {
                "summary": summary,
                "ui_elements": ui_elements[:5],
                "text_snippets": text_snippets[:3],
                "risk_flags": risk_flags
            }
            
        except Exception as e:
            logger.error(f"BLIP analysis failed: {e}")
            return self._fallback_analysis()
    
    def _optimize_image_for_blip(self, image: Image.Image) -> Image.Image:
        """Optimize image for BLIP processing"""
        # BLIP works best with 384x384 or 224x224
        target_size = 384
        
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Resize while maintaining aspect ratio
        image.thumbnail((target_size, target_size), Image.Resampling.LANCZOS)
        
        # Enhance contrast for better detection
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.2)
        
        return image
    
    def _generate_multiple_captions(self, image: Image.Image) -> Dict[str, str]:
        """Generate captions with different prompts for better understanding"""
        captions = {}
        
        # Generate general caption with better beam search
        inputs = self.processor(image, return_tensors="pt").to(self.device)
        with torch.no_grad():
            # Use more beams for better quality
            out = self.model.generate(**inputs, max_length=50, num_beams=3)
        captions['general'] = self.processor.decode(out[0], skip_special_tokens=True)
        
        # Try multiple specific prompts for better context
        prompts = [
            "a computer screen showing",
            "this is a screenshot of",
            "the application displays"
        ]
        
        for prompt in prompts:
            try:
                inputs = self.processor(image, text=prompt, return_tensors="pt").to(self.device)
                with torch.no_grad():
                    out = self.model.generate(**inputs, max_length=60, num_beams=2)
                caption = self.processor.decode(out[0], skip_special_tokens=True)
                if len(caption) > len(prompt) + 10:
                    captions[prompt] = caption
            except:
                continue
        
        return captions
    
    def _detect_ui_elements(self, image: Image.Image, captions: Dict[str, str]) -> List[str]:
        """Detect UI elements from image and captions"""
        ui_elements = []
        
        # Combine all captions
        all_text = ' '.join(captions.values()).lower()
        
        # Common UI elements to look for
        ui_patterns = {
            'browser': ['browser', 'web', 'chrome', 'firefox', 'safari', 'url', 'webpage'],
            'window': ['window', 'application', 'program', 'app'],
            'button': ['button', 'btn', 'click'],
            'menu': ['menu', 'menubar', 'navigation', 'navbar'],
            'toolbar': ['toolbar', 'tool bar', 'bar'],
            'text': ['text', 'document', 'editor', 'typing'],
            'code': ['code', 'programming', 'ide', 'editor', 'terminal'],
            'video': ['video', 'player', 'media', 'youtube'],
            'chat': ['chat', 'message', 'conversation', 'messenger'],
            'settings': ['settings', 'preferences', 'options', 'config']
        }
        
        # Check which UI elements are mentioned
        for element_type, keywords in ui_patterns.items():
            if any(keyword in all_text for keyword in keywords):
                ui_elements.append(element_type.capitalize())
        
        # Analyze image directly for common patterns
        img_array = np.array(image)
        height, width = img_array.shape[:2]
        
        # Check for header/toolbar (usually at top)
        top_region = img_array[:height//10]
        if self._is_distinct_region(top_region, img_array):
            if "Toolbar" not in ui_elements:
                ui_elements.append("Header/Toolbar")
        
        # Check for sidebar (usually at left)
        left_region = img_array[:, :width//6]
        if self._is_distinct_region(left_region, img_array):
            if "Sidebar" not in ui_elements:
                ui_elements.append("Sidebar")
        
        # If no specific elements detected, add generic ones
        if not ui_elements:
            ui_elements = ["Application window", "Display content", "User interface"]
        
        return ui_elements
    
    def _extract_text_regions(self, image: Image.Image, captions: Dict[str, str]) -> List[str]:
        """Extract text snippets from captions and image analysis"""
        text_snippets = []
        
        # Combine all captions for analysis
        all_captions = ' '.join(captions.values())
        
        import re
        
        # Look for application names or window titles
        app_patterns = [
            r'(\b[A-Z][a-z]+ [A-Z][a-z]+\b)',  # Two capitalized words
            r'(\b[A-Z]{2,}\b)',  # Acronyms
            r'(\b\w+\.com\b)',  # Domain names
            r'(\b\w+\.exe\b)',  # Executables
        ]
        
        for pattern in app_patterns:
            matches = re.findall(pattern, all_captions)
            for match in matches[:2]:
                if match not in text_snippets and len(match) > 2:
                    text_snippets.append(match)
        
        # Extract key phrases based on caption content
        lower_captions = all_captions.lower()
        
        if 'website' in lower_captions or 'web' in lower_captions:
            if 'google' in lower_captions:
                text_snippets.append("Google Search")
            elif 'youtube' in lower_captions:
                text_snippets.append("YouTube")
            elif 'facebook' in lower_captions:
                text_snippets.append("Facebook")
            else:
                text_snippets.append("Web browser")
        
        if 'code' in lower_captions or 'editor' in lower_captions:
            text_snippets.append("Code editor")
        
        if 'document' in lower_captions or 'text' in lower_captions:
            text_snippets.append("Text document")
        
        if 'terminal' in lower_captions or 'console' in lower_captions:
            text_snippets.append("Terminal")
        
        # Remove duplicates and limit
        seen = set()
        unique_snippets = []
        for snippet in text_snippets:
            if snippet not in seen:
                seen.add(snippet)
                unique_snippets.append(snippet)
        
        # If we have fewer than 3, add screen dimensions
        if len(unique_snippets) < 3:
            width, height = image.size
            unique_snippets.append(f"{width}x{height} resolution")
        
        return unique_snippets[:3]
    
    def _identify_risks(self, captions: Dict[str, str], text_snippets: List[str]) -> List[str]:
        """Identify potential privacy/security risks"""
        risks = []
        
        # Combine all text
        all_text = ' '.join(captions.values()) + ' '.join(text_snippets)
        all_text = all_text.lower()
        
        # Check for sensitive content
        if any(word in all_text for word in ['password', 'login', 'signin', 'credential']):
            risks.append('credentials')
        
        if any(word in all_text for word in ['email', 'mail', '@']):
            risks.append('email')
        
        if any(word in all_text for word in ['payment', 'card', 'bank', 'account', 'financial']):
            risks.append('financial')
        
        if any(word in all_text for word in ['personal', 'private', 'confidential']):
            risks.append('pii')
        
        return risks
    
    def _create_summary(self, captions: Dict[str, str], image: Image.Image) -> str:
        """Create coherent summary from multiple captions"""
        # Find the best caption
        best_caption = ""
        best_length = 0
        
        for prompt, caption in captions.items():
            # Clean the caption
            clean_caption = caption
            if prompt in caption:
                clean_caption = caption.replace(prompt, "").strip()
            
            # Prefer longer, more descriptive captions
            if len(clean_caption) > best_length and len(clean_caption) > 10:
                best_caption = clean_caption
                best_length = len(clean_caption)
        
        # Use general caption as fallback
        if not best_caption and 'general' in captions:
            best_caption = captions['general']
        
        if not best_caption:
            best_caption = "Computer screen"
        
        # Clean up the caption
        best_caption = best_caption.replace("a computer screen showing ", "")
        best_caption = best_caption.replace("this is a screenshot of ", "")
        best_caption = best_caption.replace("the application displays ", "")
        best_caption = best_caption.replace("a blurry image of ", "")
        best_caption = best_caption.replace("arafed ", "")  # Common BLIP artifact
        
        # Capitalize first letter
        if best_caption and not best_caption[0].isupper():
            best_caption = best_caption[0].upper() + best_caption[1:]
        
        # Add specific application detection based on visual cues
        img_array = np.array(image)
        brightness = np.mean(img_array)
        
        # Detect dark/light theme
        theme_info = ""
        if brightness < 80:
            theme_info = "Dark interface with "
        elif brightness > 180:
            theme_info = "Light interface with "
        
        # Combine theme with caption if it adds value
        if theme_info and len(best_caption) < 100:
            best_caption = theme_info + best_caption.lower()
        
        return best_caption[:200]  # Limit length
    
    def _is_distinct_region(self, region: np.ndarray, full_image: np.ndarray) -> bool:
        """Check if a region is visually distinct"""
        region_mean = np.mean(region)
        full_mean = np.mean(full_image)
        return abs(region_mean - full_mean) > 20
    
    def _fallback_analysis(self) -> Dict[str, Any]:
        """Fallback when BLIP fails"""
        current_time = datetime.now().strftime('%H:%M:%S')
        return {
            "summary": f"Screen captured at {current_time}",
            "ui_elements": ["Display content", "Application window"],
            "text_snippets": [f"Time: {current_time}", "Visual content"],
            "risk_flags": []
        }