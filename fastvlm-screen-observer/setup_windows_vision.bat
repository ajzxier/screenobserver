@echo off
echo ============================================
echo FastVLM Screen Observer - Windows Setup
echo ============================================
echo.
echo This will help you set up vision analysis on Windows
echo.
echo Choose your preferred option:
echo 1. Hugging Face Transformers (Offline, Good accuracy)
echo 2. Ollama + LLaVA (Local, Very good accuracy)  
echo 3. OpenAI GPT-4 Vision (Online, Best accuracy, Requires API key)
echo 4. Claude Vision (Online, Excellent accuracy, Requires API key)
echo 5. Basic Local Analysis (No ML, Basic functionality)
echo.
set /p choice="Enter your choice (1-5): "

if "%choice%"=="1" goto transformers
if "%choice%"=="2" goto ollama
if "%choice%"=="3" goto openai
if "%choice%"=="4" goto claude
if "%choice%"=="5" goto local

:transformers
echo.
echo Installing Hugging Face Transformers...
pip install transformers torch torchvision pillow
echo.
echo Would you like to install CUDA support for faster processing? (y/n)
set /p cuda="Enter choice: "
if "%cuda%"=="y" (
    echo Installing CUDA-enabled PyTorch...
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
)
echo.
echo Transformers installation complete!
echo The app will automatically use BLIP model for vision analysis.
goto end

:ollama
echo.
echo Setting up Ollama...
echo.
echo Please follow these steps:
echo 1. Download Ollama from: https://ollama.ai/download/windows
echo 2. Install and run Ollama
echo 3. Press any key when Ollama is running...
pause >nul
echo.
echo Pulling LLaVA model (this may take a few minutes)...
ollama pull llava
echo.
echo Installing Python client...
pip install ollama
echo.
echo Ollama + LLaVA setup complete!
goto end

:openai
echo.
echo Installing OpenAI client...
pip install openai
echo.
echo Please enter your OpenAI API key:
set /p apikey="API Key: "
setx OPENAI_API_KEY "%apikey%"
echo.
echo OpenAI GPT-4 Vision setup complete!
echo Your API key has been saved to environment variables.
goto end

:claude
echo.
echo Installing Anthropic client...
pip install anthropic
echo.
echo Please enter your Anthropic API key:
set /p apikey="API Key: "
setx ANTHROPIC_API_KEY "%apikey%"
echo.
echo Claude Vision setup complete!
echo Your API key has been saved to environment variables.
goto end

:local
echo.
echo No additional installation needed for basic local analysis.
echo The app will use computer vision techniques without ML models.
goto end

:end
echo.
echo ============================================
echo Setup Complete!
echo ============================================
echo.
echo You can now run the FastVLM Screen Observer.
echo The app will automatically detect and use the installed vision backend.
echo.
echo To start the server, run: python server\main_lite.py
echo.
pause