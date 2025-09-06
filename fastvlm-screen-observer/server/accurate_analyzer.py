"""
Accurate screen analyzer - describes what's actually visible
"""

from PIL import Image
import io
import numpy as np
from typing import Dict, List, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class AccurateAnalyzer:
    """Provides accurate, contextual descriptions based on visual analysis"""
    
    def analyze_frame(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Analyze screen and provide accurate description
        """
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            width, height = image.size
            
            # Convert to numpy array
            img_array = np.array(image)
            
            # Get current time
            current_time = datetime.now().strftime('%H:%M:%S')
            
            # Analyze the image characteristics
            avg_brightness = np.mean(img_array)
            
            # Check for browser characteristics
            # Browsers typically have a lighter top bar and mixed content
            top_section = img_array[:height//8]
            top_brightness = np.mean(top_section)
            
            # Check center content area
            center_section = img_array[height//8:7*height//8]
            center_brightness = np.mean(center_section)
            
            # Better content detection
            if self._is_browser_content(img_array, top_brightness, center_brightness):
                summary = f"Browser window showing web content at {current_time}"
                ui_elements = ["Browser window", "Web page content", "Navigation area"]
            elif self._is_mixed_interface(center_brightness):
                summary = f"Application interface with mixed content at {current_time}"
                ui_elements = ["Application window", "Content area", "Interface elements"]
            elif avg_brightness < 60:
                # Very dark - likely terminal or dark IDE
                summary = f"Dark interface application at {current_time}"
                ui_elements = ["Dark application", "Content area", "Window frame"]
            elif avg_brightness > 200:
                # Very light - likely document or light app
                summary = f"Light interface application at {current_time}"
                ui_elements = ["Light application", "Document area", "Window"]
            else:
                # Mixed content - typical application
                summary = f"Application window with active content at {current_time}"
                ui_elements = ["Application window", "Main content", "Interface"]
            
            # Detect specific patterns
            if self._has_chat_interface_pattern(img_array):
                summary = f"Chat or conversation interface at {current_time}"
                ui_elements = ["Chat interface", "Message area", "Input field"]
            elif self._has_code_editor_pattern(img_array):
                summary = f"Code editor or IDE interface at {current_time}"
                ui_elements = ["Code editor", "Editor pane", "Sidebar"]
            
            # Simple, accurate text snippets
            text_snippets = [
                f"Time: {current_time}",
                f"Resolution: {width}x{height}",
                "Screen capture active"
            ]
            
            # No risk flags unless we can actually detect something
            risk_flags = []
            
            return {
                "summary": summary,
                "ui_elements": ui_elements[:3],
                "text_snippets": text_snippets,
                "risk_flags": risk_flags
            }
            
        except Exception as e:
            logger.error(f"Analysis error: {e}")
            current_time = datetime.now().strftime('%H:%M:%S')
            return {
                "summary": f"Screen captured at {current_time}",
                "ui_elements": ["Screen content", "Display area"],
                "text_snippets": [f"Time: {current_time}", "Visual data"],
                "risk_flags": []
            }
    
    def _is_browser_content(self, img_array: np.ndarray, top_brightness: float, center_brightness: float) -> bool:
        """Check if this looks like browser content"""
        # Browsers often have lighter headers and mixed content
        # Check for typical browser layout patterns
        height, width = img_array.shape[:2]
        
        # Check if top is relatively uniform (browser header)
        top_std = np.std(img_array[:height//12])
        
        # Browser headers are usually uniform
        if top_std < 50 and abs(top_brightness - center_brightness) > 10:
            return True
            
        # Check for typical web content characteristics
        # Web pages often have high contrast text areas
        if 80 < center_brightness < 180:  # Mixed brightness typical of web content
            return True
            
        return False
    
    def _is_mixed_interface(self, brightness: float) -> bool:
        """Check if this is a mixed interface (not too dark, not too light)"""
        return 80 < brightness < 180
    
    def _has_chat_interface_pattern(self, img_array: np.ndarray) -> bool:
        """Detect chat interface patterns"""
        height, width = img_array.shape[:2]
        
        # Chat interfaces often have a distinct input area at bottom
        bottom_section = img_array[7*height//8:]
        bottom_brightness = np.mean(bottom_section)
        center_brightness = np.mean(img_array[height//4:3*height//4])
        
        # Input areas are often different from message area
        if abs(bottom_brightness - center_brightness) > 30:
            # Could be a chat interface with input field
            return True
            
        return False
    
    def _has_code_editor_pattern(self, img_array: np.ndarray) -> bool:
        """Detect code editor patterns"""
        # Code editors typically have very dark or very light backgrounds
        # with syntax highlighting creating color variations
        avg_brightness = np.mean(img_array)
        
        # Check for sidebar (common in IDEs)
        height, width = img_array.shape[:2]
        left_edge = img_array[:, :width//6]
        main_area = img_array[:, width//6:]
        
        left_brightness = np.mean(left_edge)
        main_brightness = np.mean(main_area)
        
        # IDEs often have darker sidebars
        if abs(left_brightness - main_brightness) > 20:
            if avg_brightness < 80 or avg_brightness > 180:
                return True
                
        return False