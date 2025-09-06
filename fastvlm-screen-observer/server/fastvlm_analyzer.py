"""
FastVLM-7B analyzer using Transformers with trust_remote_code
Works on Windows with CPU or CUDA
"""

import torch
from PIL import Image
from transformers import AutoTokenizer, AutoModelForCausalLM
import io
import logging
from typing import Dict, List, Any
import numpy as np
from datetime import datetime
import gc

logger = logging.getLogger(__name__)

# Singleton instance
_fastvlm_instance = None

class FastVLMAnalyzer:
    """FastVLM-7B model analyzer for Windows"""
    
    def __new__(cls):
        """Ensure only one instance exists"""
        global _fastvlm_instance
        if _fastvlm_instance is None:
            _fastvlm_instance = super().__new__(cls)
        return _fastvlm_instance
    
    def __init__(self):
        """Initialize FastVLM model once"""
        if hasattr(self, 'model'):
            return
            
        try:
            logger.info("Initializing FastVLM-7B model (this may take a few minutes on first run)...")
            
            MODEL_ID = "apple/FastVLM-7B"
            self.IMAGE_TOKEN_INDEX = -200
            
            # Load tokenizer
            logger.info("Loading FastVLM tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                MODEL_ID, 
                trust_remote_code=True
            )
            
            # Determine device and dtype
            if torch.cuda.is_available():
                self.device = "cuda"
                self.dtype = torch.float16
                device_map = "auto"
                logger.info("Using CUDA for FastVLM")
            else:
                self.device = "cpu"
                self.dtype = torch.float32
                device_map = None
                logger.info("Using CPU for FastVLM (this will be slower)")
            
            # Load model
            logger.info("Loading FastVLM model weights (7.76B parameters)...")
            logger.info("This will download ~15GB on first run")
            
            self.model = AutoModelForCausalLM.from_pretrained(
                MODEL_ID,
                torch_dtype=self.dtype,
                device_map=device_map,
                trust_remote_code=True,
                low_cpu_mem_usage=True
            )
            
            if device_map is None:
                self.model = self.model.to(self.device)
            
            self.model.eval()
            logger.info("FastVLM-7B model loaded successfully!")
            
        except Exception as e:
            logger.error(f"Failed to load FastVLM: {e}")
            logger.info("Falling back to BLIP model")
            raise
    
    def analyze_frame(self, image_bytes: bytes) -> Dict[str, Any]:
        """Analyze screen frame using FastVLM"""
        try:
            # Load image
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            
            # Resize for efficiency (FastVLM can handle various sizes)
            max_size = 768
            if max(image.size) > max_size:
                image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # Generate multiple analyses for comprehensive understanding
            analyses = []
            
            # 1. Detailed screen description
            summary = self._generate_caption(
                image, 
                "Describe exactly what is displayed on this computer screen, including the application name, window title, and main content visible:"
            )
            
            # 2. UI elements detection
            ui_response = self._generate_caption(
                image,
                "Identify the specific UI elements on this screen (windows, buttons, menus, tabs, panels):"
            )
            
            # 3. Text detection - more specific
            text_response = self._generate_caption(
                image,
                "Read and list the exact text visible on this screen. Include headings, labels, and any prominent text you can see:"
            )
            
            # 4. Application and context
            app_response = self._generate_caption(
                image,
                "What specific application, website, or window is currently active? Include the window title if visible:"
            )
            
            # Parse responses into structured format
            ui_elements = self._parse_ui_elements(ui_response)
            text_snippets = self._parse_text_snippets(text_response)
            risk_flags = self._detect_risks(summary + " " + text_response)
            
            # Create more accurate summary
            if app_response and len(app_response) > 5 and "i don" not in app_response.lower():
                # If we have good app identification, use it
                if len(summary) > 50:
                    summary = f"{app_response}. {summary}"
                else:
                    summary = app_response
            
            # Clean up summary - remove generic phrases
            summary = summary.replace("The image shows ", "")
            summary = summary.replace("This is a screenshot of ", "")
            summary = summary.replace("I can see ", "")
            
            return {
                "summary": summary[:200],  # Limit length
                "ui_elements": ui_elements[:5],
                "text_snippets": text_snippets[:3],
                "risk_flags": risk_flags
            }
            
        except Exception as e:
            logger.error(f"FastVLM analysis failed: {e}")
            return self._fallback_analysis()
    
    def _generate_caption(self, image: Image.Image, prompt: str) -> str:
        """Generate caption using FastVLM"""
        try:
            # Build chat message with image token
            messages = [
                {"role": "user", "content": f"<image>\n{prompt}"}
            ]
            
            # Render to string to place <image> token
            rendered = self.tokenizer.apply_chat_template(
                messages, 
                add_generation_prompt=True, 
                tokenize=False
            )
            
            # Split around image token
            pre, post = rendered.split("<image>", 1)
            
            # Tokenize text around image
            pre_ids = self.tokenizer(
                pre, 
                return_tensors="pt", 
                add_special_tokens=False
            ).input_ids
            
            post_ids = self.tokenizer(
                post, 
                return_tensors="pt", 
                add_special_tokens=False
            ).input_ids
            
            # Insert image token
            img_tok = torch.tensor(
                [[self.IMAGE_TOKEN_INDEX]], 
                dtype=pre_ids.dtype
            )
            
            input_ids = torch.cat([pre_ids, img_tok, post_ids], dim=1).to(self.device)
            attention_mask = torch.ones_like(input_ids, device=self.device)
            
            # Process image using the model's image processor
            # FastVLM uses the processor from transformers
            from transformers import AutoImageProcessor
            try:
                # Try to get the image processor
                if not hasattr(self, 'image_processor'):
                    self.image_processor = AutoImageProcessor.from_pretrained(
                        "apple/FastVLM-7B",
                        trust_remote_code=True
                    )
                pixel_values = self.image_processor(
                    images=image,
                    return_tensors="pt"
                )['pixel_values'].to(self.device, self.dtype)
            except:
                # Fallback: use basic tensor conversion
                import torchvision.transforms as transforms
                transform = transforms.Compose([
                    transforms.Resize((336, 336)),
                    transforms.ToTensor(),
                    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
                ])
                pixel_values = transform(image).unsqueeze(0).to(self.device, self.dtype)
            
            # Generate response
            with torch.no_grad():
                outputs = self.model.generate(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                    pixel_values=pixel_values,
                    max_new_tokens=50,
                    temperature=0.7,
                    do_sample=False,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )
            
            # Decode response
            response = self.tokenizer.decode(
                outputs[0][input_ids.shape[1]:], 
                skip_special_tokens=True
            )
            
            # Clean memory
            del pixel_values, input_ids, attention_mask, outputs
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            return response.strip()
            
        except Exception as e:
            logger.error(f"Caption generation failed: {e}")
            return ""
    
    def _parse_ui_elements(self, response: str) -> List[str]:
        """Parse UI elements from response"""
        elements = []
        
        # Common UI keywords to look for
        ui_keywords = [
            'button', 'menu', 'toolbar', 'sidebar', 'panel', 
            'window', 'dialog', 'tab', 'navbar', 'header',
            'footer', 'search', 'input', 'dropdown', 'icon'
        ]
        
        response_lower = response.lower()
        for keyword in ui_keywords:
            if keyword in response_lower:
                # Capitalize and add to list
                elements.append(keyword.capitalize())
        
        # Also parse any listed items
        lines = response.split('\n')
        for line in lines:
            line = line.strip('- •*').strip()
            if line and len(line) < 30:  # Reasonable length for UI element
                if line not in elements:
                    elements.append(line)
        
        return elements if elements else ["Application window", "User interface"]
    
    def _parse_text_snippets(self, response: str) -> List[str]:
        """Parse text snippets from response"""
        snippets = []
        
        # Remove common prefixes
        response = response.replace("I can see", "").replace("The text shows", "")
        response = response.replace("The screen displays", "").replace("visible text includes", "")
        
        # Try to extract quoted text first
        import re
        quoted = re.findall(r'"([^"]+)"', response)
        for text in quoted:
            if 2 < len(text) < 60:  # Reasonable length
                snippets.append(text)
        
        # Also look for text after colons (often used in listings)
        if ':' in response:
            parts = response.split(':')
            for i in range(1, len(parts)):
                text = parts[i].split('.')[0].split(',')[0].strip()
                if text and 2 < len(text) < 60 and text not in snippets:
                    snippets.append(text)
        
        # Split by newlines and common delimiters
        if len(snippets) < 3:
            lines = response.replace('- ', '\n').replace('• ', '\n').replace('. ', '\n').split('\n')
            for line in lines:
                line = line.strip()
                # Skip generic descriptions
                if line and 3 < len(line) < 50:
                    if not any(skip in line.lower() for skip in ['i can', 'there is', 'shows', 'displays', 'visible']):
                        if line not in snippets:
                            snippets.append(line)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_snippets = []
        for s in snippets:
            if s not in seen:
                seen.add(s)
                unique_snippets.append(s)
        
        return unique_snippets[:3]
    
    def _detect_risks(self, text: str) -> List[str]:
        """Detect privacy/security risks"""
        risks = []
        text_lower = text.lower()
        
        risk_patterns = {
            'email': ['email', '@', 'mail', 'inbox'],
            'password': ['password', 'login', 'credential', 'auth'],
            'financial': ['bank', 'payment', 'card', 'account', '$'],
            'personal': ['ssn', 'social security', 'phone', 'address']
        }
        
        for risk_type, keywords in risk_patterns.items():
            if any(keyword in text_lower for keyword in keywords):
                risks.append(risk_type)
        
        return risks
    
    def _fallback_analysis(self) -> Dict[str, Any]:
        """Fallback when FastVLM fails"""
        current_time = datetime.now().strftime('%H:%M:%S')
        return {
            "summary": f"Screen captured at {current_time}",
            "ui_elements": ["Display content"],
            "text_snippets": [f"Time: {current_time}"],
            "risk_flags": []
        }