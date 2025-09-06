import torch
from transformers import AutoModel, AutoTokenizer
from PIL import Image
import io
import json
import logging
from typing import Dict, Any, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FastVLMHandler:
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.IMAGE_TOKEN_INDEX = -200
        self.device = None
        self.initialized = False
        
    def initialize(self):
        """Initialize the FastVLM-7B model and tokenizer"""
        try:
            logger.info("Loading FastVLM-7B model...")
            
            # Determine device
            if torch.cuda.is_available():
                self.device = "cuda"
            elif torch.backends.mps.is_available():
                self.device = "mps"
            else:
                self.device = "cpu"
                
            logger.info(f"Using device: {self.device}")
            
            # Load model with proper configuration
            self.model = AutoModel.from_pretrained(
                "apple/FastVLM-7B",
                trust_remote_code=True,
                torch_dtype=torch.float16 if self.device != "cpu" else torch.float32,
                device_map="auto" if self.device == "cuda" else None
            )
            
            if self.device == "mps":
                self.model = self.model.to(self.device)
                
            self.tokenizer = AutoTokenizer.from_pretrained("apple/FastVLM-7B")
            
            self.initialized = True
            logger.info("Model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize model: {e}")
            # Fallback to mock mode for development
            self.initialized = False
            logger.warning("Running in mock mode - model not loaded")
    
    def analyze_frame(self, image_bytes: bytes) -> Dict[str, Any]:
        """Analyze a frame using FastVLM-7B"""
        
        if not self.initialized:
            # Return mock data if model not loaded
            return self._mock_analysis()
            
        try:
            # Load image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Prepare prompt
            prompt = """<image>
Return JSON with keys:
- "summary": 1–2 sentences of what's on screen
- "ui_elements": [buttons/menus/app names/domains recognized]
- "text_snippets": up to 3 short OCR snippets if visible
- "risk_flags": ["email","pii","financial"] if applicable"""
            
            # Process with model
            if hasattr(self.model, 'get_vision_tower'):
                # Use vision tower for preprocessing
                vision_tower = self.model.get_vision_tower()
                if hasattr(vision_tower, 'image_processor'):
                    processed = vision_tower.image_processor(images=image, return_tensors="pt")
                else:
                    # Fallback processing
                    processed = self._preprocess_image(image)
            else:
                processed = self._preprocess_image(image)
            
            # Tokenize prompt
            inputs = self.tokenizer(prompt, return_tensors="pt", padding=True)
            
            # Move to device
            if self.device != "cpu":
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                if isinstance(processed, dict):
                    processed = {k: v.to(self.device) if torch.is_tensor(v) else v 
                               for k, v in processed.items()}
            
            # Generate response
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=200,
                    temperature=0.7,
                    do_sample=True
                )
            
            # Decode response
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Parse JSON from response
            try:
                # Extract JSON from response
                json_start = response.find('{')
                json_end = response.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = response[json_start:json_end]
                    return json.loads(json_str)
                else:
                    # Fallback if JSON not found
                    return self._create_structured_response(response)
            except json.JSONDecodeError:
                return self._create_structured_response(response)
                
        except Exception as e:
            logger.error(f"Analysis error: {e}")
            return self._error_response(str(e))
    
    def _preprocess_image(self, image: Image.Image) -> torch.Tensor:
        """Basic image preprocessing"""
        # Resize to standard size
        image = image.resize((336, 336))
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        # Convert to tensor
        import torchvision.transforms as transforms
        transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        return transform(image).unsqueeze(0)
    
    def _mock_analysis(self) -> Dict[str, Any]:
        """Return mock analysis for development"""
        import random
        mock_summaries = [
            "Desktop showing web browser with developer documentation",
            "Code editor with Python script visible",
            "Terminal window running commands",
            "Web application dashboard with charts",
            "File explorer showing project structure"
        ]
        
        mock_elements = [
            ["Chrome", "address bar", "tabs"],
            ["VS Code", "file tree", "terminal"],
            ["Safari", "bookmarks", "navigation"],
            ["Finder", "sidebar", "toolbar"],
            ["Terminal", "prompt", "commands"]
        ]
        
        return {
            "summary": random.choice(mock_summaries),
            "ui_elements": random.choice(mock_elements),
            "text_snippets": ["localhost:3000", "FastVLM Screen Observer", "def analyze_frame"],
            "risk_flags": []
        }
    
    def _create_structured_response(self, text: str) -> Dict[str, Any]:
        """Create structured response from unstructured text"""
        # Extract meaningful information from text
        words = text.lower().split()
        
        # Detect UI elements
        ui_keywords = ["button", "menu", "window", "browser", "app", "safari", "chrome", "firefox"]
        ui_elements = [word for word in ui_keywords if word in words]
        
        # Detect risk flags
        risk_keywords = {"email": ["email", "@"], "pii": ["name", "address", "phone"], 
                        "financial": ["bank", "credit", "payment", "dollar", "$"]}
        risk_flags = []
        for flag, keywords in risk_keywords.items():
            if any(keyword in words for keyword in keywords):
                risk_flags.append(flag)
        
        return {
            "summary": text[:100] if len(text) > 100 else text,
            "ui_elements": ui_elements[:5],
            "text_snippets": [],
            "risk_flags": risk_flags
        }
    
    def _error_response(self, error: str) -> Dict[str, Any]:
        """Return error response"""
        return {
            "summary": f"Analysis error: {error[:50]}",
            "ui_elements": [],
            "text_snippets": [],
            "risk_flags": [],
            "error": True
        }

# Global handler instance
model_handler = FastVLMHandler()