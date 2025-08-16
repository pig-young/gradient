# AI Chat Interface

A simple Flask web application that provides a chat interface for interacting with Google's Gemini AI.

## Setup

1. Create a Python virtual environment:
```bash
python -m venv venv
```

2. Activate the virtual environment:
- Windows:
```bash
venv\Scripts\activate
```
- Unix/MacOS:
```bash
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file in the root directory and add your Gemini API key:
```
GEMINI_API_KEY=your_api_key_here
```

## Running the Application

1. Make sure your virtual environment is activated
2. Run the Flask application:
```bash
python app.py
```
3. Open your browser and navigate to `http://localhost:5000`

## Features

- Modern, responsive UI using Tailwind CSS
- Real-time chat interface
- Integration with Google's Gemini AI
- Error handling and user feedback
- Support for both click and Enter key to send messages