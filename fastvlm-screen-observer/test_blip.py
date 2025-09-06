"""
Test BLIP model installation and functionality
"""

print("Testing BLIP model installation...")

try:
    from transformers import BlipProcessor, BlipForConditionalGeneration
    import torch
    from PIL import Image
    import numpy as np
    
    print("[OK] Imports successful")
    
    # Initialize model
    print("Loading BLIP model (this will download ~400MB on first run)...")
    model_name = "Salesforce/blip-image-captioning-base"
    processor = BlipProcessor.from_pretrained(model_name)
    model = BlipForConditionalGeneration.from_pretrained(model_name)
    print("[OK] Model loaded successfully")
    
    # Create a test image
    print("Creating test image...")
    test_image = Image.new('RGB', (640, 480), color='white')
    pixels = np.array(test_image)
    # Add some variation
    pixels[100:200, 100:300] = [200, 200, 255]  # Light blue rectangle
    pixels[250:350, 350:500] = [255, 200, 200]  # Light red rectangle
    test_image = Image.fromarray(pixels.astype('uint8'))
    
    # Test caption generation
    print("Generating caption...")
    inputs = processor(test_image, return_tensors="pt")
    out = model.generate(**inputs, max_length=50)
    caption = processor.decode(out[0], skip_special_tokens=True)
    print(f"[OK] Generated caption: '{caption}'")
    
    # Test conditional generation
    print("Testing conditional generation...")
    text = "This is a screenshot showing"
    inputs = processor(test_image, text, return_tensors="pt")
    out = model.generate(**inputs, max_length=100)
    detailed = processor.decode(out[0], skip_special_tokens=True)
    print(f"[OK] Detailed description: '{detailed}'")
    
    print("\n[SUCCESS] BLIP model is working correctly!")
    print("The FastVLM Screen Observer can now use BLIP for vision analysis.")
    
except ImportError as e:
    print(f"[ERROR] Import error: {e}")
    print("Please install: pip install transformers torch torchvision pillow")
    
except Exception as e:
    print(f"[ERROR] Error: {e}")
    print("There may be an issue with the model or dependencies.")