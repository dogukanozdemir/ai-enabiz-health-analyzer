# AI E-Nabız Health Analyzer

A powerful AI-powered health data analyzer that extracts, visualizes, and analyzes your medical data from Turkey's e-Nabız system. Get intelligent insights about your health trends through advanced LLM analysis and have conversational interactions about your health data.

## Features

### 🔐 Multi-User System
- Support for multiple user profiles
- Automatic user detection from e-Nabız session
- Secure data isolation per user
- Easy profile switching

### 🩺 Comprehensive Health Tracking
- **Blood Tests**: Automatic extraction and visualization of all lab results
- **Imaging Reports**: Radiology reports with full details
- **Trend Analysis**: Visual charts showing how your health metrics change over time
- **Out-of-Range Detection**: Instant alerts for abnormal test results

### 🤖 AI-Powered Analysis
- **Health Insights**: Get detailed AI analysis of your health trends using OpenAI or Anthropic Claude
- **Smart Categorization**: Automatic grouping of tests by medical category
- **Health Chatbot**: Ask questions about your health data in natural language
- **Conversational AI**: Chat with AI that has full access to your medical history

### 🔌 Browser Extension
- One-click session capture
- Automatic data synchronization
- Works with Chrome, Edge, and Firefox
- No manual cookie copying required

### 📊 Data Management
- **Export**: Download your data in LLM-friendly formats
- **Delete**: Remove all data for a specific user profile
- **Local Storage**: All data stays on your machine
- **Privacy First**: No data shared except during AI analysis

## Tech Stack

- **Backend**: FastAPI (Python)
- **Frontend**: React + TypeScript + Vite
- **Database**: SQLite
- **AI**: OpenAI GPT-4 & Anthropic Claude Sonnet
- **Containerization**: Docker/Podman compatible

## Prerequisites

- **Docker and Docker Compose** (or Podman and podman-compose)
- **OpenAI API Key** and/or **Anthropic API Key**
- **Browser**: Chrome, Edge, or Firefox

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/e-nabiz-health-analyzer.git
cd e-nabiz-health-analyzer
```

### 2. Configure Environment

Create a `.env` file in the root directory:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```env
# LLM Provider (openai or anthropic)
LLM_PROVIDER=openai

# API Keys
OPENAI_API_KEY=sk-proj-your-openai-key-here
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here

# CORS Origins
CORS_ORIGINS=http://localhost:3000,http://localhost:5173

# Database
DATABASE_URL=sqlite+aiosqlite:///./data/health.db
```

### 3. Start the Application

**Using Docker Compose:**

```bash
docker-compose up -d
```

**Using Podman:**

```bash
podman-compose up -d
```

### 4. Install Browser Extension

1. Open your browser's extension page:
   - **Chrome/Edge**: Navigate to `chrome://extensions/`
   - **Firefox**: Navigate to `about:debugging#/runtime/this-firefox`

2. Enable **Developer Mode** (Chrome/Edge) or click **Load Temporary Add-on** (Firefox)

3. Click **Load unpacked** (Chrome/Edge) or select any file in the extension folder (Firefox)

4. Select the `browser-extension` folder from this project

### 5. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Usage

### Getting Started

#### Step 1: Capture e-Nabız Session

1. Go to [e-Nabız](https://enabiz.gov.tr) and log in
2. Navigate to "Tahlillerim" (My Tests) page
3. Click the browser extension icon
4. Click **"Capture & Send Session"**
5. Wait for confirmation

#### Step 2: Sync Your Data

1. Open the app at http://localhost:3000
2. Click the **"🔄 Sync"** button in the header
3. Wait for data to be fetched (may take 1-2 minutes)
4. Your profile will be automatically detected and created

#### Step 3: Explore Your Health Data

- **Dashboard**: Overview of your health data and recent out-of-range tests
- **Blood Tests**: All tests grouped by category with trend charts
- **Imaging**: View all radiology and imaging reports
- **AI Analysis**: Get comprehensive health insights from AI
- **Chat**: Ask questions about your health in natural language

### Multi-User Support

- Use the **user selector** dropdown in the header to switch between profiles
- Each user's data is automatically associated with their e-Nabız TC Kimlik
- Click **"🗑️ Delete Data"** to permanently remove a user's data

### AI Analysis

1. Click **"AI Analysis"** in the navigation
2. Click **"Run New Analysis"**
3. Wait for AI to analyze your health data
4. View structured insights including:
   - Executive Summary
   - Key Findings
   - Trends Analysis
   - Areas of Concern
   - Recommendations

### Health Chatbot

1. Click **"Chat"** in the navigation
2. Type your question (e.g., "What's my latest hemoglobin level?")
3. AI will respond with personalized answers based on your health data
4. Chat history is saved per user

## Project Structure

```
e-nabiz-health-analyzer/
├── backend/                  # FastAPI backend
│   ├── app/
│   │   ├── api/             # API endpoints
│   │   │   └── routes/
│   │   ├── models/          # Database models
│   │   ├── services/        # Business logic
│   │   └── config.py        # Configuration
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 # React frontend
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── pages/           # Page components
│   │   ├── context/         # React context
│   │   └── services/        # API services
│   ├── Dockerfile
│   └── package.json
├── browser-extension/        # Browser extension
│   ├── manifest.json
│   ├── popup.html
│   ├── popup.js
│   └── background.js
├── data/                     # Database files (not in git)
├── docker-compose.yml
├── .env.example
└── README.md
```

## API Endpoints

### Session Management
- `POST /api/session/login` - Store e-Nabız session

### Data Synchronization
- `GET /api/data/sync` - Fetch data from e-Nabız

### User Management
- `GET /api/users` - List all user profiles
- `GET /api/users/current` - Get current user info
- `DELETE /api/users/{user_id}/data` - Delete user data

### Health Data
- `GET /api/dashboard` - Dashboard statistics
- `GET /api/tests` - Get blood tests
- `GET /api/tests/grouped` - Get tests grouped by category
- `GET /api/imaging` - Get imaging reports

### AI Features
- `POST /api/analysis/analyze` - Run AI health analysis
- `GET /api/analysis/history` - Get analysis history
- `POST /api/chat/message` - Send chat message
- `GET /api/chat/history/{user_id}` - Get chat history

### Export
- `GET /api/export` - Export health data

For full API documentation, visit http://localhost:8000/docs

## Troubleshooting

### Session Expired / No Data

**Problem**: After clicking sync, no data appears or you get a 401 error.

**Solution**: e-Nabız sessions expire quickly (15-30 minutes):
1. Log in to e-Nabız again
2. Go to "Tahlillerim" page
3. Capture a fresh session using the extension
4. Click sync immediately

### LLM Analysis Not Working

**Problem**: AI analysis fails or returns errors.

**Solution**:
1. Check that your API key is correct in `.env`
2. Verify you have API credits/quota remaining
3. Check backend logs: `docker-compose logs backend`

### Port Already in Use

**Problem**: Can't start the app, port 3000 or 8000 already in use.

**Solution**:
```bash
# Stop existing containers
docker-compose down

# Or change ports in docker-compose.yml
```

### Database Issues

**Problem**: Database locked or corrupted.

**Solution**:
```bash
# Stop containers
docker-compose down

# Remove database (WARNING: deletes all data)
rm -rf data/*.db

# Restart
docker-compose up -d
```

### Extension Not Working

**Problem**: Extension doesn't capture session or shows errors.

**Solution**:
1. Make sure you're on `enabiz.gov.tr` domain
2. Check browser console (F12) for errors
3. Reload the extension
4. Make sure the backend is running

## Development

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

### Running Without Docker

You can run both backend and frontend locally without Docker for development. Make sure to:
1. Set environment variables in `.env`
2. Run backend on port 8000
3. Run frontend on port 3000

## Security & Privacy

### Data Security
- All health data is stored locally in SQLite (`data/health.db`)
- Database files are excluded from version control
- e-Nabız session cookies are stored securely

### Privacy
- No data is sent to external services except LLM providers during analysis
- Personal identifiers (TC Kimlik) are NOT sent to LLM providers
- You control your data and can delete it anytime

### API Keys
- Never commit `.env` file to version control
- Rotate API keys regularly
- Monitor API usage for anomalies

### Best Practices
- Run on localhost only (default)
- Use HTTPS if deploying remotely
- Enable full-disk encryption
- Backup `data/` directory regularly

## License

MIT License - See LICENSE file for details.

## Disclaimer

This is an independent project and is not affiliated with or endorsed by the Turkish Ministry of Health or the e-Nabız system. 

**Medical Disclaimer**: This application is for personal health tracking purposes only and is not a medical device. Always consult with qualified healthcare professionals for medical advice, diagnosis, or treatment. The AI-generated insights are for informational purposes only and should not be used as a substitute for professional medical advice.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues, questions, or suggestions, please open an issue on GitHub.

---

**Made with ❤️ for better health data accessibility**
