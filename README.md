# Team Meeting App

A multi-agent chat application where multiple AI "team members" can collaborate on ideas in a natural conversation flow.

## Features

- **Multiple AI Agents**: Claude Code CLI, Gemini, Anthropic API, OpenAI, and OpenRouter
- **Natural Conversation Flow**: Agents respond organically based on context and expertise
- **Streaming Responses**: See agent responses in real-time
- **File Upload**: Attach code, documents, and images for context
- **Agent Personalities**: Each agent has a distinct voice and area of expertise
- **Session Persistence**: Conversations are saved automatically

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      React Frontend                          │
│              (Chat UI + WebSocket Client)                    │
└────────────────────────────┬────────────────────────────────┘
                             │ WebSocket + REST API
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                           │
│  ┌─────────────┐  ┌─────────────┐  ┌────────────────────┐  │
│  │WebSocket    │  │Chat Manager │  │Agent Orchestrator  │  │
│  │Handler      │  │             │  │(Natural flow)      │  │
│  └─────────────┘  └─────────────┘  └──────────┬─────────┘  │
└────────────────────────────────────────────────────┼────────┘
                                                     │
                  ┌──────────────────────────────────┼──────────┐
                  │                                  │          │
                  ▼                                  ▼          ▼
           ┌─────────────┐                    ┌─────────┐ ┌─────────┐
           │Claude Code  │                    │Gemini   │ │OpenAI   │
           │CLI Agent    │                    │API Agent│ │Agent    │
           └─────────────┘                    └─────────┘ └─────────┘
                  │                                  │          │
                  └──────────────────────────────────┴──────────┘
                                                   ▼
                                          ┌─────────────────┐
                                          │  Anthropic API  │
                                          │  OpenRouter     │
                                          └─────────────────┘
```

## Setup

### Prerequisites

- Python 3.9+
- Node.js 18+
- (Optional) Claude Code CLI installed

### Backend Setup

1. Navigate to the backend directory:
```bash
cd team-meeting-app/backend
```

2. Create a virtual environment and install dependencies:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r ../requirements.txt
```

3. Configure your environment:
```bash
cp ../.env.example ../.env
```

Edit `.env` and add your API keys:
```env
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=...
OPENROUTER_API_KEY=sk-or-...
```

4. Start the backend server:
```bash
cd ..
python -m backend.main
```

The backend will run on `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will run on `http://localhost:5173`

## Usage

1. Open `http://localhost:5173` in your browser
2. Type a message to start the conversation
3. Watch as agents respond naturally based on their expertise
4. Attach files for additional context
5. Use "New Chat" to start a fresh conversation

## Agent Configuration

### Claude CLI Agent
- Uses the Claude Code CLI in headless mode
- Requires `claude` CLI to be installed and in PATH
- Personality: Senior architect focused on best practices

### Gemini Agent
- Uses Google's Gemini API
- Requires `GEMINI_API_KEY`
- Personality: Research specialist with technical depth

### Anthropic API Agent
- Uses Anthropic's Claude API directly
- Requires `ANTHROPIC_API_KEY`
- Personality: Pragmatic engineer focused on shipping

### OpenAI Agent
- Uses OpenAI's GPT models
- Requires `OPENAI_API_KEY`
- Personality: Creative thinker exploring alternatives

### OpenRouter Agent
- Uses OpenRouter to access diverse models
- Requires `OPENROUTER_API_KEY`
- Personality: Generalist with diverse perspectives

## Natural Conversation Flow

The orchestrator manages natural conversation flow:

1. **User sends message** → All agents evaluate their interest
2. **First response** → Highest-scoring agent responds (streaming)
3. **Chime-in window** → After each response, other agents can add their thoughts
4. **Cycle continues** → Until no one has more to add or max responses reached

This prevents the "cacophony" problem while enabling organic back-and-forth.

## Project Structure

```
team-meeting-app/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── config.py            # Configuration
│   ├── chat/
│   │   ├── models.py        # Data models
│   │   ├── manager.py       # Session management
│   │   └── websocket.py     # WebSocket handler
│   ├── agents/
│   │   ├── base.py          # Base agent class
│   │   ├── orchestrator.py  # Conversation flow
│   │   ├── claude_cli.py    # Claude CLI agent
│   │   ├── gemini.py        # Gemini agent
│   │   ├── anthropic.py     # Anthropic API agent
│   │   ├── openai.py        # OpenAI agent
│   │   └── openrouter.py    # OpenRouter agent
│   └── uploads/             # File storage
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── hooks/           # Custom hooks
│   │   └── types/           # TypeScript types
│   └── package.json
└── requirements.txt
```

## API Endpoints

- `GET /api/agents` - List all agents
- `GET /api/sessions` - List all sessions
- `POST /api/sessions` - Create new session
- `GET /api/sessions/{id}` - Get session details
- `DELETE /api/sessions/{id}` - Delete session
- `POST /api/upload` - Upload file
- `WS /ws/{session_id}` - WebSocket connection

## License

MIT
