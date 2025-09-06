# FastVLM Screen Observer - Windows Vision Options

Since FastVLM-7B requires Apple Silicon (M1/M2/M3 Macs), here are the best alternatives for Windows:

## Quick Start

Run `setup_windows_vision.bat` and choose your preferred option!

## Available Options

### 1. **Hugging Face Transformers** (Recommended for Offline Use)
- **Model**: BLIP (Salesforce/blip-image-captioning-base)
- **Pros**: Works offline, good accuracy, CUDA support
- **Cons**: Not as advanced as FastVLM
- **Install**: 
  ```bash
  pip install transformers torch torchvision pillow
  # For GPU acceleration:
  pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
  ```

### 2. **Ollama + LLaVA** (Best Local Alternative)
- **Model**: LLaVA (Large Language and Vision Assistant)
- **Pros**: Runs locally, very good accuracy, closest to FastVLM
- **Cons**: Requires Ollama installation
- **Install**:
  1. Download Ollama: https://ollama.ai/download/windows
  2. Run: `ollama pull llava`
  3. Install client: `pip install ollama`

### 3. **OpenAI GPT-4 Vision** (Best Accuracy)
- **Model**: GPT-4 with vision capabilities
- **Pros**: Excellent accuracy, understands complex scenes
- **Cons**: Requires API key, costs money, needs internet
- **Install**:
  ```bash
  pip install openai
  # Set environment variable: OPENAI_API_KEY=your_key
  ```

### 4. **Claude 3 Vision** (Excellent Accuracy)
- **Model**: Claude 3 Opus/Sonnet with vision
- **Pros**: Great accuracy, good at understanding UI
- **Cons**: Requires API key, costs money, needs internet
- **Install**:
  ```bash
  pip install anthropic
  # Set environment variable: ANTHROPIC_API_KEY=your_key
  ```

### 5. **Local Computer Vision** (Basic Fallback)
- **Model**: None (uses image processing)
- **Pros**: No dependencies, always works
- **Cons**: Very basic descriptions
- **Install**: Nothing needed!

## How It Works

The `WindowsVisionAnalyzer` class automatically detects which backends are available and uses the best one. Priority order:

1. Transformers (if installed)
2. Ollama (if running with LLaVA)
3. Local analysis (always available)

You can also specify a backend manually:

```python
from windows_vision_analyzer import WindowsVisionAnalyzer

# Auto-select best available
analyzer = WindowsVisionAnalyzer(backend="auto")

# Or specify directly
analyzer = WindowsVisionAnalyzer(backend="transformers")  # or "ollama", "gpt4v", "claude", "local"
```

## Performance Comparison

| Backend | Speed | Accuracy | Cost | Internet | GPU Support |
|---------|-------|----------|------|----------|------------|
| Transformers | Fast | Good | Free | No | Yes (CUDA) |
| Ollama+LLaVA | Medium | Very Good | Free | No | Yes |
| GPT-4 Vision | Medium | Excellent | Paid | Yes | N/A |
| Claude Vision | Medium | Excellent | Paid | Yes | N/A |
| Local | Very Fast | Basic | Free | No | No |

## Recommendations

- **For best offline experience**: Use Ollama + LLaVA
- **For best accuracy**: Use GPT-4 Vision or Claude
- **For fastest setup**: Use Transformers
- **For no dependencies**: Use Local analysis

## Alternative: Run FastVLM on Cloud

If you really need FastVLM specifically, consider:

1. **Mac Mini in Cloud**: Rent a Mac Mini M2 from services like MacStadium
2. **CI/CD Services**: Use GitHub Actions with macOS runners
3. **Remote Mac**: Access a friend's Mac via screen sharing
4. **AWS EC2 Mac Instances**: Expensive but official

## Running the Application

After setting up your preferred vision backend:

```bash
# Start the backend server
cd fastvlm-screen-observer/server
python main_lite.py

# In another terminal, start the frontend
cd fastvlm-screen-observer/ui
npm run dev
```

The application will automatically use the best available vision model for analyzing your screen captures!