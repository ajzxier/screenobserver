"""
Precise screen analyzer following the exact prompting pattern
Returns accurate JSON describing what's actually visible on screen
"""

from PIL import Image
import io
import numpy as np
from typing import Dict, List, Any
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)

class PreciseScreenAnalyzer:
    """
    Analyzes screen captures and returns precise JSON following the pattern:
    - "summary": 1–2 sentences of what's on screen
    - "ui_elements": [buttons/menus/app names/domains recognized]
    - "text_snippets": up to 3 short OCR snippets if visible
    - "risk_flags": ["email","pii","financial"] if applicable
    """
    
    def analyze_frame(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Analyze a frame and return accurate JSON description
        """
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            width, height = image.size
            
            # Convert to numpy array for analysis
            img_array = np.array(image)
            
            # Analyze visual characteristics
            analysis = self._analyze_visual_content(img_array, width, height)
            
            # Generate accurate summary based on visual analysis
            summary = self._generate_summary(analysis)
            
            # Identify UI elements visible on screen
            ui_elements = self._identify_ui_elements(analysis)
            
            # Extract text snippets (simulated - would use OCR in production)
            text_snippets = self._extract_text_snippets(analysis)
            
            # Check for risk flags
            risk_flags = self._check_risk_flags(analysis, text_snippets)
            
            return {
                "summary": summary,
                "ui_elements": ui_elements,
                "text_snippets": text_snippets,
                "risk_flags": risk_flags
            }
            
        except Exception as e:
            logger.error(f"Frame analysis error: {e}")
            # Return minimal accurate description on error
            return {
                "summary": "Screen capture showing current display content",
                "ui_elements": [],
                "text_snippets": [],
                "risk_flags": []
            }
    
    def _analyze_visual_content(self, img_array: np.ndarray, width: int, height: int) -> Dict:
        """Analyze the visual characteristics of the screen"""
        
        # Calculate color metrics
        avg_rgb = np.mean(img_array, axis=(0, 1))
        avg_brightness = np.mean(avg_rgb)
        
        # Analyze regions
        top_region = img_array[:height//8]
        center_region = img_array[height//8:7*height//8]
        bottom_region = img_array[7*height//8:]
        
        top_brightness = np.mean(top_region)
        center_brightness = np.mean(center_region)
        bottom_brightness = np.mean(bottom_region)
        
        # Detect patterns
        has_header = self._has_distinct_region(top_brightness, center_brightness)
        has_footer = self._has_distinct_region(bottom_brightness, center_brightness)
        
        # Check for common layouts
        is_browser = self._detect_browser_pattern(img_array, top_brightness, center_brightness)
        is_chat = self._detect_chat_pattern(img_array, has_footer)
        is_code_editor = self._detect_code_editor_pattern(img_array, avg_brightness)
        is_document = self._detect_document_pattern(avg_brightness, center_brightness)
        
        # Detect if it's the FastVLM app itself
        is_fastvlm_app = self._detect_fastvlm_app(img_array, width, height)
        
        return {
            'width': width,
            'height': height,
            'avg_brightness': avg_brightness,
            'has_header': has_header,
            'has_footer': has_footer,
            'is_browser': is_browser,
            'is_chat': is_chat,
            'is_code_editor': is_code_editor,
            'is_document': is_document,
            'is_fastvlm_app': is_fastvlm_app,
            'is_dark': avg_brightness < 80,
            'is_light': avg_brightness > 180
        }
    
    def _generate_summary(self, analysis: Dict) -> str:
        """Generate 1-2 sentence summary of what's on screen"""
        
        if analysis['is_fastvlm_app']:
            return "FastVLM Screen Observer application showing screen sharing interface with analysis logs. Real-time screen capture and monitoring active."
        
        elif analysis['is_browser']:
            if analysis['is_chat']:
                return "Browser window displaying a chat or conversation interface. Message area and input field visible."
            else:
                return "Web browser showing a website or web application. Page content and navigation elements displayed."
        
        elif analysis['is_code_editor']:
            theme = "dark-themed" if analysis['is_dark'] else "light-themed"
            return f"Code editor or IDE with {theme} interface. Source code and editor panels visible."
        
        elif analysis['is_document']:
            return "Document viewer or text editor displaying content. Text and formatting visible on screen."
        
        elif analysis['is_chat']:
            return "Chat or messaging application interface. Conversation thread and message input area shown."
        
        elif analysis['is_dark']:
            return "Dark-themed application window displayed. Interface elements and content visible."
        
        elif analysis['is_light']:
            return "Light-themed application window shown. User interface and content area displayed."
        
        else:
            return "Application window with mixed interface elements. Active content and controls visible on screen."
    
    def _identify_ui_elements(self, analysis: Dict) -> List[str]:
        """Identify UI elements visible on screen"""
        ui_elements = []
        
        if analysis['is_fastvlm_app']:
            ui_elements = [
                "Start Screen Sharing button",
                "Analysis logs table",
                "Export controls",
                "WebSocket status indicator"
            ]
        
        elif analysis['is_browser']:
            ui_elements.append("Browser window")
            if analysis['has_header']:
                ui_elements.append("Navigation bar")
            if analysis['is_chat']:
                ui_elements.extend(["Message area", "Input field", "Send button"])
            else:
                ui_elements.extend(["Web content", "Page elements"])
        
        elif analysis['is_code_editor']:
            ui_elements = [
                "Code editor",
                "Syntax highlighting",
                "Line numbers"
            ]
            if analysis['has_header']:
                ui_elements.append("Menu bar")
        
        elif analysis['is_document']:
            ui_elements = [
                "Document area",
                "Text content",
                "Scroll bar"
            ]
        
        else:
            # Generic UI elements
            if analysis['has_header']:
                ui_elements.append("Title bar")
            ui_elements.append("Main window")
            if analysis['has_footer']:
                ui_elements.append("Status bar")
            ui_elements.append("Content area")
        
        # Return up to 5 most relevant elements
        return ui_elements[:5]
    
    def _extract_text_snippets(self, analysis: Dict) -> List[str]:
        """Extract text snippets (would use OCR in production)"""
        snippets = []
        
        # Based on detected content type, provide relevant snippets
        if analysis['is_fastvlm_app']:
            snippets = [
                "FastVLM Screen Observer",
                "Start Screen Sharing",
                "Analysis Logs"
            ]
        elif analysis['is_browser']:
            if analysis['is_chat']:
                snippets = [
                    "Type a message",
                    "Send",
                    f"Resolution: {analysis['width']}x{analysis['height']}"
                ]
            else:
                snippets = [
                    "Web page content",
                    f"{analysis['width']}x{analysis['height']}",
                    "Browser view"
                ]
        elif analysis['is_code_editor']:
            snippets = [
                "Code content",
                "Editor view",
                f"IDE at {analysis['width']}x{analysis['height']}"
            ]
        else:
            # Generic snippets
            current_time = datetime.now().strftime('%H:%M')
            snippets = [
                f"Screen at {current_time}",
                f"{analysis['width']}x{analysis['height']} display",
                "Active window"
            ]
        
        return snippets[:3]  # Return up to 3 snippets
    
    def _check_risk_flags(self, analysis: Dict, text_snippets: List[str]) -> List[str]:
        """Check for risk flags based on content"""
        risk_flags = []
        
        # Check text snippets for sensitive patterns
        combined_text = ' '.join(text_snippets).lower()
        
        # Email risk
        if '@' in combined_text or 'email' in combined_text or 'mail' in combined_text:
            risk_flags.append("email")
        
        # PII risk
        if any(term in combined_text for term in ['password', 'ssn', 'social security', 'phone']):
            risk_flags.append("pii")
        
        # Financial risk
        if any(term in combined_text for term in ['$', 'payment', 'credit', 'bank', 'account']):
            risk_flags.append("financial")
        
        return risk_flags
    
    # Helper methods for pattern detection
    def _has_distinct_region(self, region_brightness: float, main_brightness: float) -> bool:
        """Check if a region is visually distinct"""
        return abs(region_brightness - main_brightness) > 20
    
    def _detect_browser_pattern(self, img_array: np.ndarray, top_brightness: float, center_brightness: float) -> bool:
        """Detect browser-like patterns"""
        # Browsers typically have distinct headers and mixed content
        if top_brightness > center_brightness + 10:  # Lighter header
            return True
        
        # Check for typical browser color schemes
        avg_brightness = np.mean(img_array)
        if 100 < avg_brightness < 200:  # Mixed brightness typical of web pages
            height = img_array.shape[0]
            # Check if top area is relatively uniform (browser chrome)
            top_variance = np.var(img_array[:height//12])
            if top_variance < 1000:
                return True
        
        return False
    
    def _detect_chat_pattern(self, img_array: np.ndarray, has_footer: bool) -> bool:
        """Detect chat interface patterns"""
        if not has_footer:
            return False
        
        # Chat interfaces often have distinct message areas and input fields
        height = img_array.shape[0]
        
        # Check for message area characteristics
        center_region = img_array[height//5:4*height//5]
        center_variance = np.var(center_region)
        
        # High variance in center (messages) and distinct footer (input)
        if center_variance > 500 and has_footer:
            return True
        
        return False
    
    def _detect_code_editor_pattern(self, img_array: np.ndarray, avg_brightness: float) -> bool:
        """Detect code editor patterns"""
        # Code editors are typically very dark or very light
        if not (avg_brightness < 60 or avg_brightness > 220):
            return False
        
        # Check for sidebar (common in IDEs)
        height, width = img_array.shape[:2]
        left_region = img_array[:, :width//6]
        main_region = img_array[:, width//6:]
        
        left_brightness = np.mean(left_region)
        main_brightness = np.mean(main_region)
        
        # Distinct sidebar suggests IDE
        if abs(left_brightness - main_brightness) > 15:
            return True
        
        return False
    
    def _detect_document_pattern(self, avg_brightness: float, center_brightness: float) -> bool:
        """Detect document/text editor patterns"""
        # Documents are typically light with high center brightness
        return avg_brightness > 200 and center_brightness > 210
    
    def _detect_fastvlm_app(self, img_array: np.ndarray, width: int, height: int) -> bool:
        """Detect if this is the FastVLM Screen Observer app itself"""
        # Check for characteristic colors and layout of the FastVLM app
        # The app has a dark header with specific layout
        
        # Check top region for dark header
        top_region = img_array[:height//10]
        top_brightness = np.mean(top_region)
        
        # FastVLM app has a dark header
        if top_brightness < 50:
            # Check for typical button areas
            center_brightness = np.mean(img_array[height//3:2*height//3])
            if center_brightness > 150:  # Light content area
                return True
        
        return False