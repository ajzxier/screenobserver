"""
Test if FastVLM-7B can run on Windows
"""

print("Testing FastVLM-7B on Windows...")
print("-" * 50)

import sys
import torch

print(f"Python version: {sys.version}")
print(f"PyTorch version: {torch.__version__}")
print(f"CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"CUDA version: {torch.version.cuda}")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
print("-" * 50)

try:
    print("\n1. Testing tokenizer import...")
    from transformers import AutoTokenizer
    
    print("2. Loading FastVLM tokenizer with trust_remote_code...")
    tokenizer = AutoTokenizer.from_pretrained(
        "apple/FastVLM-7B",
        trust_remote_code=True
    )
    print("   [OK] Tokenizer loaded!")
    
    print("\n3. Testing model import...")
    from transformers import AutoModelForCausalLM
    
    print("4. Checking if we can load FastVLM model...")
    print("   Note: This will download ~15GB on first run")
    print("   Loading with CPU dtype for testing...")
    
    # Try to just load the config first
    from transformers import AutoConfig
    config = AutoConfig.from_pretrained(
        "apple/FastVLM-7B",
        trust_remote_code=True
    )
    print(f"   [OK] Model config loaded: {config.model_type}")
    print(f"   Model has {config.num_hidden_layers} layers")
    
    response = input("\nDo you want to try loading the full model? (y/n): ")
    if response.lower() == 'y':
        print("\n5. Loading full FastVLM-7B model...")
        print("   This may take several minutes and use significant RAM...")
        
        model = AutoModelForCausalLM.from_pretrained(
            "apple/FastVLM-7B",
            torch_dtype=torch.float32,
            trust_remote_code=True,
            low_cpu_mem_usage=True,
            device_map=None  # Don't auto-map on CPU
        )
        print("   [OK] Model loaded successfully!")
        
        # Check model size
        param_count = sum(p.numel() for p in model.parameters())
        print(f"   Model has {param_count/1e9:.2f}B parameters")
        
        print("\n[SUCCESS] FastVLM-7B can run on Windows!")
        print("You can use it with the FastVLM Screen Observer!")
    else:
        print("\n[INFO] Model loading skipped.")
        print("The tokenizer and config work, so the full model should load too.")
        
except ImportError as e:
    print(f"\n[ERROR] Import failed: {e}")
    print("Make sure transformers is installed: pip install transformers")
    
except Exception as e:
    print(f"\n[ERROR] {e}")
    print("\nPossible solutions:")
    print("1. Make sure you have enough RAM (16GB+ recommended)")
    print("2. Try with GPU if available")
    print("3. Use BLIP model as fallback (already configured)")
    
print("\n" + "=" * 50)
print("Test complete!")