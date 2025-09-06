"""
Windows-compatible vision analyzer using various model options
Provides accurate screen analysis without requiring Apple Silicon
"""

import io
import json
import logging
from typing import Dict, List, Any, Optional
from PIL import Image
import numpy as np
from datetime import datetime
import base64

logger = logging.getLogger(__name__)

class WindowsVisionAnalyzer:
    """
    Windows-compatible vision analysis with multiple backend options
    """
    
    def __init__(self, backend: str = "auto"):
        """
        Initialize with specified backend
        Backends: 'transformers', 'ollama', 'gpt4v', 'claude', 'local', 'auto'
        """
        self.backend = backend
        self.model = None
        self.processor = None
        
        if backend == "auto":
            self._auto_select_backend()
        else:
            self._initialize_backend(backend)
    
    def _auto_select_backend(self):
        """Auto-select best available backend"""
        # Try improved BLIP first - it works reliably on Windows 
        try:
            from improved_blip_analyzer import ImprovedBLIPAnalyzer
            # Get singleton instance (won't reload model)
            if not hasattr(self, 'analyzer'):
                self.analyzer = ImprovedBLIPAnalyzer()
            self.backend = 'improved_blip'
            logger.info("Using Improved BLIP analyzer for accurate screen analysis")
            return
        except Exception as e:
            logger.debug(f"Failed to initialize improved BLIP: {e}")
        
        # Try FastVLM as second option (has issues on Windows)
        try:
            from fastvlm_analyzer import FastVLMAnalyzer
            if not hasattr(self, 'analyzer'):
                self.analyzer = FastVLMAnalyzer()
            self.backend = 'fastvlm'
            logger.info("Using FastVLM-7B model")
            return
        except Exception as e:
            logger.debug(f"Failed to initialize FastVLM: {e}")
        
        # Try backends in order of preference
        backends_to_try = ['transformers', 'ollama', 'local']
        
        for backend in backends_to_try:
            try:
                self._initialize_backend(backend)
                logger.info(f"Successfully initialized {backend} backend")
                self.backend = backend
                return
            except Exception as e:
                logger.debug(f"Failed to initialize {backend}: {e}")
        
        # Fallback to local analysis
        self.backend = 'local'
        logger.info("Using local visual analysis (no ML model)")
    
    def _initialize_backend(self, backend: str):
        """Initialize specific backend"""
        
        if backend == "transformers":
            # Option 1: Hugging Face Transformers (works on Windows with CUDA/CPU)
            try:
                from transformers import BlipProcessor, BlipForConditionalGeneration
                import torch
                
                # Use BLIP model which works well for image captioning
                model_name = "Salesforce/blip-image-captioning-base"
                self.processor = BlipProcessor.from_pretrained(model_name)
                self.model = BlipForConditionalGeneration.from_pretrained(model_name)
                
                # Use CUDA if available, otherwise CPU
                if torch.cuda.is_available():
                    self.model = self.model.to("cuda")
                    logger.info("Using CUDA for acceleration")
                else:
                    logger.info("Using CPU (install CUDA for faster processing)")
                    
            except ImportError:
                raise Exception("Install transformers: pip install transformers torch pillow")
        
        elif backend == "ollama":
            # Option 2: Ollama with LLaVA (runs locally on Windows)
            try:
                import ollama
                # Check if ollama is running and has llava model
                self.ollama_client = ollama.Client()
                # Test connection
                models = self.ollama_client.list()
                if not any('llava' in m['name'] for m in models['models']):
                    raise Exception("LLaVA model not found. Run: ollama pull llava")
                logger.info("Using Ollama with LLaVA model")
            except ImportError:
                raise Exception("Install ollama: pip install ollama")
            except Exception as e:
                raise Exception(f"Ollama not available: {e}")
        
        elif backend == "gpt4v":
            # Option 3: OpenAI GPT-4 Vision (requires API key)
            try:
                import openai
                import os
                if not os.getenv("OPENAI_API_KEY"):
                    raise Exception("Set OPENAI_API_KEY environment variable")
                self.openai_client = openai.OpenAI()
                logger.info("Using OpenAI GPT-4 Vision API")
            except ImportError:
                raise Exception("Install openai: pip install openai")
        
        elif backend == "claude":
            # Option 4: Claude Vision API (requires API key)
            try:
                import anthropic
                import os
                if not os.getenv("ANTHROPIC_API_KEY"):
                    raise Exception("Set ANTHROPIC_API_KEY environment variable")
                self.claude_client = anthropic.Anthropic()
                logger.info("Using Claude Vision API")
            except ImportError:
                raise Exception("Install anthropic: pip install anthropic")
        
        elif backend == "local":
            # Option 5: Local computer vision (no ML required)
            logger.info("Using local visual analysis without ML model")
    
    def analyze_frame(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Analyze screen frame using selected backend
        """
        try:
            if self.backend == "fastvlm":
                return self.analyzer.analyze_frame(image_bytes)
            elif self.backend == "improved_blip":
                return self.analyzer.analyze_frame(image_bytes)
            elif self.backend == "transformers":
                return self._analyze_with_transformers(image_bytes)
            elif self.backend == "ollama":
                return self._analyze_with_ollama(image_bytes)
            elif self.backend == "gpt4v":
                return self._analyze_with_gpt4v(image_bytes)
            elif self.backend == "claude":
                return self._analyze_with_claude(image_bytes)
            else:
                return self._analyze_locally(image_bytes)
                
        except Exception as e:
            logger.error(f"Analysis failed: {e}, falling back to local")
            return self._analyze_locally(image_bytes)
    
    def _analyze_with_transformers(self, image_bytes: bytes) -> Dict[str, Any]:
        """Use Hugging Face Transformers for analysis"""
        import torch
        
        image = Image.open(io.BytesIO(image_bytes))
        
        # Generate caption
        inputs = self.processor(image, return_tensors="pt")
        if torch.cuda.is_available():
            inputs = {k: v.to("cuda") for k, v in inputs.items()}
        
        out = self.model.generate(**inputs, max_length=50)
        caption = self.processor.decode(out[0], skip_special_tokens=True)
        
        # Generate detailed description with prompting
        text = "This is a screenshot showing"
        inputs = self.processor(image, text, return_tensors="pt")
        if torch.cuda.is_available():
            inputs = {k: v.to("cuda") for k, v in inputs.items()}
        
        out = self.model.generate(**inputs, max_length=100)
        detailed = self.processor.decode(out[0], skip_special_tokens=True)
        
        # Extract UI elements from description
        ui_elements = self._extract_ui_elements(detailed)
        text_snippets = self._extract_text_mentions(detailed)
        risk_flags = self._detect_risks(detailed)
        
        return {
            "summary": caption if len(caption) > 10 else detailed[:100],
            "ui_elements": ui_elements,
            "text_snippets": text_snippets,
            "risk_flags": risk_flags
        }
    
    def _analyze_with_ollama(self, image_bytes: bytes) -> Dict[str, Any]:
        """Use Ollama with LLaVA for analysis"""
        import base64
        
        # Convert image to base64
        img_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        # Create prompt for structured output
        prompt = """Analyze this screenshot and provide a JSON response with:
        1. "summary": A 1-2 sentence description of what's on screen
        2. "ui_elements": List of visible UI elements (buttons, menus, etc.)
        3. "text_snippets": Any readable text (max 3 snippets)
        4. "risk_flags": Any privacy concerns like "email", "pii", "financial"
        
        Respond ONLY with valid JSON."""
        
        response = self.ollama_client.generate(
            model='llava',
            prompt=prompt,
            images=[img_base64]
        )
        
        try:
            # Parse JSON response
            result = json.loads(response['response'])
            return result
        except:
            # Fallback parsing
            text = response['response']
            return {
                "summary": text[:100],
                "ui_elements": self._extract_ui_elements(text),
                "text_snippets": self._extract_text_mentions(text),
                "risk_flags": self._detect_risks(text)
            }
    
    def _analyze_with_gpt4v(self, image_bytes: bytes) -> Dict[str, Any]:
        """Use OpenAI GPT-4 Vision for analysis"""
        import base64
        
        # Convert to base64
        img_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        response = self.openai_client.chat.completions.create(
            model="gpt-4-vision-preview",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """Analyze this screenshot and provide a JSON response with:
                            - "summary": 1-2 sentence description
                            - "ui_elements": visible UI elements
                            - "text_snippets": readable text (max 3)
                            - "risk_flags": privacy concerns
                            Return ONLY valid JSON."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{img_base64}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=300
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            return result
        except:
            return self._analyze_locally(image_bytes)
    
    def _analyze_with_claude(self, image_bytes: bytes) -> Dict[str, Any]:
        """Use Claude Vision API for analysis"""
        import base64
        
        # Convert to base64
        img_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        response = self.claude_client.messages.create(
            model="claude-3-opus-20240229",
            max_tokens=300,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """Analyze this screenshot and provide a JSON response with:
                            - "summary": 1-2 sentence description of what's visible
                            - "ui_elements": list of UI elements you can see
                            - "text_snippets": any readable text (max 3 snippets)
                            - "risk_flags": privacy concerns if any
                            Return ONLY the JSON object."""
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": img_base64
                            }
                        }
                    ]
                }
            ]
        )
        
        try:
            result = json.loads(response.content[0].text)
            return result
        except:
            return self._analyze_locally(image_bytes)
    
    def _analyze_locally(self, image_bytes: bytes) -> Dict[str, Any]:
        """Local visual analysis without ML models"""
        try:
            image = Image.open(io.BytesIO(image_bytes))
            width, height = image.size
            img_array = np.array(image)
            
            # Detect basic visual characteristics
            avg_brightness = np.mean(img_array)
            is_dark = avg_brightness < 60
            is_light = avg_brightness > 200
            
            # Detect layout
            has_header = self._detect_header(img_array)
            has_sidebar = self._detect_sidebar(img_array)
            
            # Generate summary
            time_str = datetime.now().strftime('%H:%M:%S')
            if is_dark:
                summary = f"Dark-themed application window captured at {time_str}"
            elif is_light:
                summary = f"Light-themed application or document captured at {time_str}"
            elif has_header and has_sidebar:
                summary = f"Application with navigation elements captured at {time_str}"
            else:
                summary = f"Screen showing active content at {time_str}"
            
            # Detect UI elements
            ui_elements = []
            if has_header:
                ui_elements.append("Header/toolbar")
            if has_sidebar:
                ui_elements.append("Sidebar/navigation")
            ui_elements.append("Main content area")
            
            return {
                "summary": summary,
                "ui_elements": ui_elements[:3],
                "text_snippets": [
                    f"Screen at {time_str}",
                    f"{width}x{height} display",
                    "Content visible"
                ],
                "risk_flags": []
            }
            
        except Exception as e:
            logger.error(f"Local analysis failed: {e}")
            return {
                "summary": "Screen capture",
                "ui_elements": ["Display content"],
                "text_snippets": ["Visual data"],
                "risk_flags": []
            }
    
    def _detect_header(self, img_array: np.ndarray) -> bool:
        """Detect if image has a header region"""
        height = img_array.shape[0]
        top_region = img_array[:height//10]
        body_region = img_array[height//10:]
        
        top_brightness = np.mean(top_region)
        body_brightness = np.mean(body_region)
        
        return abs(top_brightness - body_brightness) > 20
    
    def _detect_sidebar(self, img_array: np.ndarray) -> bool:
        """Detect if image has a sidebar"""
        width = img_array.shape[1]
        left_region = img_array[:, :width//5]
        center_region = img_array[:, width//5:]
        
        left_brightness = np.mean(left_region)
        center_brightness = np.mean(center_region)
        
        return abs(left_brightness - center_brightness) > 20
    
    def _extract_ui_elements(self, text: str) -> List[str]:
        """Extract UI element mentions from text"""
        ui_keywords = ['button', 'menu', 'toolbar', 'sidebar', 'panel', 'window', 
                       'tab', 'dialog', 'form', 'input', 'search', 'navigation']
        elements = []
        text_lower = text.lower()
        
        for keyword in ui_keywords:
            if keyword in text_lower:
                elements.append(keyword.capitalize())
        
        return elements[:3] if elements else ["Window", "Content area"]
    
    def _extract_text_mentions(self, text: str) -> List[str]:
        """Extract text snippet mentions"""
        # Look for quoted text or specific mentions
        import re
        quotes = re.findall(r'"([^"]*)"', text)
        if quotes:
            return quotes[:3]
        
        # Fallback
        return ["Screen text", "Display content", datetime.now().strftime('%H:%M')]
    
    def _detect_risks(self, text: str) -> List[str]:
        """Detect privacy risk indicators"""
        risks = []
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['email', '@', 'mail']):
            risks.append('email')
        if any(word in text_lower for word in ['password', 'ssn', 'social security']):
            risks.append('pii')
        if any(word in text_lower for word in ['bank', 'credit', 'payment', '$']):
            risks.append('financial')
        
        return risks


# Instructions for different backends:
"""
INSTALLATION INSTRUCTIONS FOR WINDOWS:

Option 1: Hugging Face Transformers (Recommended for offline use)
------------------------------------------------------------------
pip install transformers torch torchvision pillow
# For CUDA support (faster):
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

Option 2: Ollama + LLaVA (Good local option)
--------------------------------------------
1. Download Ollama from: https://ollama.ai/download/windows
2. Install and run Ollama
3. Pull LLaVA model: ollama pull llava
4. Install Python client: pip install ollama

Option 3: OpenAI GPT-4 Vision (Best accuracy, requires API key)
---------------------------------------------------------------
pip install openai
# Set environment variable: OPENAI_API_KEY=your_key_here

Option 4: Claude Vision (Great accuracy, requires API key)
----------------------------------------------------------
pip install anthropic
# Set environment variable: ANTHROPIC_API_KEY=your_key_here

Option 5: Local Analysis (No dependencies, basic functionality)
---------------------------------------------------------------
# Already included, no installation needed

The analyzer will auto-detect and use the best available option!
"""