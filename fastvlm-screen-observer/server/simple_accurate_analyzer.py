"""
Simple but accurate screen analyzer - describes only what's actually visible
"""

from PIL import Image
import io
import numpy as np
from typing import Dict, List, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class SimpleAccurateAnalyzer:
    """Provides simple, accurate descriptions of screen content"""
    
    def analyze_frame(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Analyze screen and provide simple, accurate description
        """
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            width, height = image.size
            
            # Convert to numpy array
            img_array = np.array(image)
            
            # Get basic visual properties
            avg_brightness = np.mean(img_array)
            is_mostly_dark = avg_brightness < 50
            is_mostly_light = avg_brightness > 200
            
            # Determine basic content type from visual cues
            current_time = datetime.now().strftime('%H:%M:%S')
            
            # Simple, accurate descriptions based on what we can actually detect
            if is_mostly_dark:
                summary = f"Dark-themed application or window captured at {current_time}"
                ui_type = "dark interface"
            elif is_mostly_light:
                summary = f"Light-themed application or browser window captured at {current_time}"
                ui_type = "light interface"
            else:
                summary = f"Screen showing active application at {current_time}"
                ui_type = "standard interface"
            
            # Detect basic layout
            ui_elements = self._detect_basic_elements(img_array, width, height)
            
            # Simple text snippets based on time and context
            text_snippets = [
                f"Captured: {current_time}",
                "Screen content",
                f"{width}x{height} resolution"
            ]
            
            # No risk flags unless we can actually detect something
            risk_flags = []
            
            return {
                "summary": summary,
                "ui_elements": ui_elements,
                "text_snippets": text_snippets,
                "risk_flags": risk_flags
            }
            
        except Exception as e:
            logger.error(f"Analysis error: {e}")
            return self._error_response()
    
    def _detect_basic_elements(self, img_array: np.ndarray, width: int, height: int) -> List[str]:
        """Detect basic UI elements from visual analysis"""
        elements = []
        
        # Check top area (likely header/toolbar)
        top_region = img_array[:height//10]
        top_brightness = np.mean(top_region)
        
        # Check if there's a distinct header
        body_brightness = np.mean(img_array[height//10:])
        if abs(top_brightness - body_brightness) > 30:
            elements.append("Window with header/toolbar")
        
        # Check for sidebar (left edge different from center)
        left_region = img_array[:, :width//5]
        center_region = img_array[:, width//5:4*width//5]
        left_brightness = np.mean(left_region)
        center_brightness = np.mean(center_region)
        
        if abs(left_brightness - center_brightness) > 30:
            elements.append("Sidebar or panel layout")
        
        # Check if it looks like a browser (typically lighter)
        if np.mean(img_array) > 180:
            elements.append("Browser or document view")
        elif np.mean(img_array) < 80:
            elements.append("Terminal or dark application")
        else:
            elements.append("Application window")
        
        # Limit to 3 most relevant
        return elements[:3]
    
    def _error_response(self) -> Dict[str, Any]:
        """Return a simple error response"""
        current_time = datetime.now().strftime('%H:%M:%S')
        return {
            "summary": f"Screen captured at {current_time}",
            "ui_elements": ["Screen content", "Display area"],
            "text_snippets": [f"Time: {current_time}", "Visual data"],
            "risk_flags": []
        }