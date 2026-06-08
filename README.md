# 🤖 Social Media Automation

An intelligent AI-powered automation tool that automates content creation and publishing for LinkedIn. The system fetches trending topics, evaluates their relevance to your business, generates engaging posts using AI, and manages the entire workflow from drafts to publication.

## Features

- **🔍 Trend Fetching**: Automatically fetches trending topics from multiple sources (TechCrunch RSS, Google Trends)
- **🧠 AI Content Generation**: Uses AI (Nvidia Nemotron model via OpenRouter) to generate relevant LinkedIn posts
- **📊 Relevance Evaluation**: Intelligently evaluates how trending topics connect to your core business
- **💼 LinkedIn Integration**: Direct publishing to LinkedIn with OAuth2 authentication
- **📋 Draft Management**: Review, edit, and approve AI-generated content before publishing
- **📅 Scheduling**: Automatically schedule posts for publication
- **🗂️ Database Tracking**: Keep complete history of drafts, scheduled, and published posts
- **⚙️ Account Management**: Manage multiple LinkedIn accounts
- **🔄 Background Jobs**: Automated scheduled jobs to continuously generate fresh content

## Project Structure

```
social_media_automation/
├── app.py                          # Main Streamlit application
├── requirements.txt                # Python dependencies
├── .env                           # Environment variables (create this)
└── src/
    ├── worker.py                  # Background scheduler and job definitions
    ├── ai/
    │   └── generator.py           # AI content generation and evaluation
    ├── database/
    │   ├── db.py                  # Database configuration
    │   └── models.py              # SQLAlchemy data models
    ├── publisher/
    │   ├── linkedin.py            # LinkedIn API client
    │   └── linkedin_auth.py       # LinkedIn OAuth2 authentication
    └── trends/
        └── fetcher.py             # Trend fetching from various sources
```

## Prerequisites

- Python 3.8+
- LinkedIn Developer Account
- OpenRouter API Key (for AI content generation)
- `.env` file with required credentials

## Installation

1. **Clone the repository** (if applicable):
   ```bash
   cd social_media_automation
   ```

2. **Create a Python virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv\Scripts\activate  # On Windows
   # OR
   source venv/bin/activate      # On macOS/Linux
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Create a `.env` file** in the project root with the following variables:
   ```env
   # OpenRouter API Key (get from https://openrouter.ai)
   OPENROUTER_API_KEY=your_openrouter_api_key_here

   # LinkedIn OAuth Credentials
   LINKEDIN_CLIENT_ID=your_linkedin_client_id
   LINKEDIN_CLIENT_SECRET=your_linkedin_client_secret
   LINKEDIN_REDIRECT_URI=http://localhost:8501/callback

   # Database (optional, defaults to SQLite)
   DATABASE_URL=sqlite:///./social_media.db
   ```

## Setup Instructions

### 1. LinkedIn Developer Setup

1. Go to [LinkedIn Developers](https://www.linkedin.com/developers/apps)
2. Create a new app
3. Request access to LinkedIn Sign In and Share on LinkedIn products
4. Get your `Client ID` and `Client Secret`
5. Set Authorized redirect URLs to `http://localhost:8501/callback`

### 2. OpenRouter API Setup

1. Visit [OpenRouter.ai](https://openrouter.ai)
2. Sign up and get your API key
3. Add it to your `.env` file

### 3. Database Initialization

The database will be automatically created on first run. It includes tables for:
- `posts` - Stores all generated, scheduled, and published posts
- `accounts` - Stores connected LinkedIn accounts

## Running the Application

### Option 1: Streamlit Dashboard (Interactive)

```bash
streamlit run app.py
```

The dashboard will open at `http://localhost:8501` and provides:
- **✍️ Drafts Pipeline**: View AI-generated drafts, manually fetch trends, and generate content
- **📅 Scheduled & History**: See scheduled posts and publishing history
- **⚙️ Accounts**: Manage connected LinkedIn accounts

### Option 2: Background Worker (Automated)

Run the background scheduler to automatically generate and manage content:

```bash
python src/worker.py
```

The worker will:
- Run scheduled jobs to fetch trends periodically
- Generate content drafts automatically
- Manage post scheduling and publishing

## Workflow

### Manual Workflow (via Dashboard)

1. Open the Streamlit app
2. Go to **"✍️ Drafts Pipeline"** tab
3. Click **"Fetch Trends and Generate Drafts"**
4. Review generated post drafts
5. Edit content if needed
6. Approve to add to scheduled queue
7. Posts are published at scheduled times

### Automated Workflow (via Background Worker)

1. Start the background worker (`python src/worker.py`)
2. The worker automatically:
   - Fetches trending topics at scheduled intervals
   - Evaluates relevance to your business
   - Generates LinkedIn post drafts
   - Stores them in the database for review

## Configuration

### Customize Core Service
Edit the `core_service` parameter in `src/ai/generator.py` to match your business:
```python
evaluate_trend_relevance(trend_title, core_service="Your Core Service")
```

### Adjust Trend Evaluation
Modify the AI prompt in `src/ai/generator.py` to change how trends are evaluated for relevance.

### Schedule Jobs
Edit the scheduler setup in `src/worker.py` to adjust how frequently trends are fetched and content is generated.

## Database Models

### Post
- `id`: Unique identifier
- `topic`: Trending topic being discussed
- `platform`: Social media platform (default: LinkedIn)
- `content`: The generated post content
- `status`: DRAFT, APPROVED, PUBLISHED, REJECTED, or FAILED
- `created_at`: When the draft was created
- `scheduled_time`: When the post should be published
- `published_time`: When the post was actually published
- `external_url`: Link to the published post
- `error_message`: Any errors during publishing

### Account
- `id`: Unique identifier
- Stores LinkedIn account credentials and OAuth tokens

## Troubleshooting

### Posts not generating
- Check that `OPENROUTER_API_KEY` is correctly set in `.env`
- Verify internet connection
- Check logs for API errors

### LinkedIn publishing fails
- Ensure LinkedIn OAuth credentials are correct
- Verify the token hasn't expired
- Check that your LinkedIn app has the right permissions

### Database errors
- Ensure you have write permissions in the project directory
- Try deleting `social_media.db` to reset the database
- Check that SQLAlchemy is properly installed

### Streamlit connection issues
- Make sure port 8501 is not in use
- Try: `streamlit run app.py --server.port 8502`

## Technologies Used

- **Framework**: Streamlit (UI), SQLAlchemy (ORM)
- **AI**: OpenAI client → OpenRouter (Nvidia Nemotron-3-Super-120B)
- **API Integration**: LinkedIn Graph API, PyTrends, TechCrunch RSS
- **Scheduling**: APScheduler
- **Database**: SQLite (default)
- **Authentication**: OAuth2 (LinkedIn)

## License

[Add your license here]

## Contributing

[Add contribution guidelines here]

## Support

For issues or questions, please create an issue or contact the development team.
