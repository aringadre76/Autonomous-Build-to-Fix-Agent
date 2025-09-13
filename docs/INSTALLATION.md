# Installation Guide

This guide will help you set up the Autonomous Build-to-Fix Agent for your development environment.

## Prerequisites

- Python 3.11 or higher
- PostgreSQL 12 or higher
- Git
- Docker (optional, for Unity builds)
- Unity License (for Unity projects)

## Quick Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Autonomous-Build-to-Fix-Agent
```

### 2. Run Setup Script

```bash
./scripts/setup.sh
```

This script will:
- Create a `.env` file from the template
- Install Python dependencies
- Set up the database
- Run database migrations

### 3. Configure Environment

Edit the `.env` file with your API keys and configuration:

```bash
nano .env
```

Required configuration:
- `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`
- `GITHUB_TOKEN` or `GITLAB_TOKEN`
- `DATABASE_URL`
- `WEBHOOK_SECRET`

### 4. Start the Application

```bash
./scripts/start.sh
```

The API will be available at `http://localhost:8000`

## Docker Setup (Recommended for Unity)

### 1. Run Docker Setup

```bash
./scripts/docker-setup.sh
```

### 2. Add Unity License

Place your Unity license file (`Unity_lic.ulf`) in the `unity-license/` directory.

### 3. Start with Docker

```bash
docker-compose -f docker-compose.unity.yml up
```

## Manual Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Database

```bash
createdb buildfix_db
```

### 3. Run Migrations

```bash
alembic upgrade head
```

### 4. Start the Application

```bash
python3 src/main.py
```

## Configuration Options

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `OPENAI_API_KEY` | OpenAI API key | Yes* | - |
| `ANTHROPIC_API_KEY` | Anthropic API key | Yes* | - |
| `GITHUB_TOKEN` | GitHub personal access token | Yes* | - |
| `GITLAB_TOKEN` | GitLab personal access token | Yes* | - |
| `DATABASE_URL` | PostgreSQL connection string | Yes | `postgresql://postgres:password@localhost:5432/buildfix_db` |
| `REDIS_URL` | Redis connection string | No | `redis://localhost:6379` |
| `WEBHOOK_SECRET` | Webhook secret for security | Yes | - |
| `WEBHOOK_PORT` | Port for the webhook server | No | `8000` |
| `UNITY_LICENSE_FILE` | Path to Unity license file | No | - |
| `UNITY_VERSION` | Unity version to use | No | `2022.3.15f1` |
| `MAX_FIX_ATTEMPTS` | Maximum fix attempts per failure | No | `3` |
| `SANDBOX_TIMEOUT` | Timeout for sandbox operations (seconds) | No | `300` |
| `PR_AUTO_MERGE` | Enable automatic PR merging | No | `false` |

*At least one LLM API key and one Git token is required.

### LLM Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_MODEL` | LLM model to use | `gpt-4` |
| `LLM_TEMPERATURE` | LLM temperature (0.0-1.0) | `0.1` |
| `LLM_MAX_TOKENS` | Maximum tokens for LLM responses | `4000` |

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Ensure PostgreSQL is running
   - Check `DATABASE_URL` in `.env`
   - Verify database exists: `psql -l | grep buildfix_db`

2. **API Key Issues**
   - Verify API keys are valid and have proper permissions
   - Check rate limits for your API keys

3. **Unity Build Failures**
   - Ensure Unity license is properly configured
   - Check Unity version compatibility
   - Verify Docker is running (for containerized builds)

4. **Webhook Issues**
   - Verify webhook secret matches your CI/CD configuration
   - Check firewall settings for webhook port
   - Ensure webhook URL is accessible from your CI/CD system

### Logs

Application logs are stored in the `logs/` directory. Check these files for detailed error information:

- `app.log` - General application logs
- `webhook.log` - Webhook processing logs
- `fix_agent.log` - Fix agent operation logs

### Support

For additional support:
1. Check the logs for error details
2. Review the API documentation at `http://localhost:8000/docs`
3. Create an issue in the repository with detailed error information
