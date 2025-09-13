# Configuration Guide

This guide explains how to configure the Autonomous Build-to-Fix Agent for your specific needs.

## Environment Configuration

### API Keys

#### LLM Providers

You need at least one LLM API key:

**OpenAI (Recommended)**
```bash
OPENAI_API_KEY=sk-your-openai-api-key-here
```

**Anthropic Claude**
```bash
ANTHROPIC_API_KEY=sk-ant-your-anthropic-api-key-here
```

#### Git Providers

You need at least one Git provider token:

**GitHub**
```bash
GITHUB_TOKEN=ghp_your-github-token-here
```

**GitLab**
```bash
GITLAB_TOKEN=glpat-your-gitlab-token-here
```

### Database Configuration

**PostgreSQL (Required)**
```bash
DATABASE_URL=postgresql://username:password@host:port/database_name
```

**Redis (Optional, for caching)**
```bash
REDIS_URL=redis://host:port/database_number
```

### Webhook Configuration

**Webhook Security**
```bash
WEBHOOK_SECRET=your-secure-random-string-here
WEBHOOK_PORT=8000
```

### Unity Configuration

**Unity License**
```bash
UNITY_LICENSE_FILE=/path/to/unity.ulf
UNITY_VERSION=2022.3.15f1
```

### Agent Behavior

**Fix Attempts**
```bash
MAX_FIX_ATTEMPTS=3
SANDBOX_TIMEOUT=300
PR_AUTO_MERGE=false
```

**LLM Settings**
```bash
LLM_MODEL=gpt-4
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=4000
```

## CI/CD Integration

### GitHub Actions

Add this to your `.github/workflows/build.yml`:

```yaml
name: Build and Test

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Setup Unity
      uses: game-ci/unity-setup@v2
      with:
        unity-version: 2022.3.15f1
    
    - name: Build Unity Project
      uses: game-ci/unity-builder@v2
      with:
        targetPlatform: StandaloneLinux64
        projectPath: .
    
    - name: Notify Build Fix Agent
      if: failure()
      run: |
        curl -X POST "${{ secrets.BUILD_FIX_AGENT_URL }}/api/webhooks/github" \
          -H "Content-Type: application/json" \
          -H "X-Hub-Signature-256: sha256=${{ secrets.WEBHOOK_SIGNATURE }}" \
          -d @$GITHUB_EVENT_PATH
```

### GitLab CI

Add this to your `.gitlab-ci.yml`:

```yaml
stages:
  - build
  - test

variables:
  UNITY_VERSION: "2022.3.15f1"

build:
  stage: build
  image: unityci/editor:ubuntu-2022.3.15f1-base-1.0.0
  script:
    - unity-editor -batchmode -quit -projectPath . -buildTarget StandaloneLinux64
  artifacts:
    paths:
      - Build/
    expire_in: 1 hour
  after_script:
    - |
      if [ $CI_JOB_STATUS = "failed" ]; then
        curl -X POST "$BUILD_FIX_AGENT_URL/api/webhooks/gitlab" \
          -H "Content-Type: application/json" \
          -H "X-Gitlab-Token: $WEBHOOK_SECRET" \
          -d @$CI_PROJECT_DIR/.gitlab-ci.yml
      fi
```

## Unity Project Setup

### Build Script

Create `Assets/Editor/BuildScript.cs`:

```csharp
using UnityEngine;
using UnityEditor;
using System.IO;

public class BuildScript
{
    [MenuItem("Build/Build All")]
    public static void BuildAll()
    {
        string buildPath = "Build/";
        
        if (!Directory.Exists(buildPath))
        {
            Directory.CreateDirectory(buildPath);
        }
        
        BuildPlayerOptions buildPlayerOptions = new BuildPlayerOptions();
        buildPlayerOptions.scenes = new[] { "Assets/Scenes/Main.unity" };
        buildPlayerOptions.locationPathName = buildPath + "Game";
        buildPlayerOptions.target = BuildTarget.StandaloneLinux64;
        buildPlayerOptions.options = BuildOptions.None;
        
        BuildPipeline.BuildPlayer(buildPlayerOptions);
    }
}
```

### Project Settings

Ensure your Unity project has:

1. **Player Settings**
   - Company Name: Your company
   - Product Name: Your game
   - Version: 1.0.0

2. **Build Settings**
   - Target Platform: Linux (for CI)
   - Development Build: Enabled (for debugging)

3. **Package Manager**
   - Install required packages
   - Update to latest versions

## Error Patterns

### Common Unity Errors

The agent recognizes these error patterns:

**Compilation Errors**
- Missing semicolons
- Undefined variables
- Type mismatches
- Missing using statements

**Build Errors**
- Missing references
- Asset import failures
- Platform-specific issues

**Test Failures**
- Unit test failures
- Integration test failures
- Performance test failures

### Custom Error Patterns

You can extend error recognition by modifying `src/services/error_parser.py`:

```python
def add_custom_pattern(self, pattern_name: str, regex_pattern: str):
    self.unity_error_patterns[pattern_name] = regex_pattern
```

## Monitoring and Logging

### Log Levels

Configure logging levels in your environment:

```bash
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL
```

### Log Files

Logs are stored in the `logs/` directory:

- `app.log` - General application logs
- `webhook.log` - Webhook processing logs
- `fix_agent.log` - Fix agent operation logs
- `validation.log` - Build validation logs

### Metrics

Monitor these key metrics:

- **Success Rate**: Percentage of successful fixes
- **MTTR**: Mean Time To Resolution
- **PR Acceptance Rate**: Percentage of PRs accepted by humans
- **False Positive Rate**: Percentage of incorrect fixes

## Security Considerations

### API Keys

- Store API keys securely
- Use environment variables, not hardcoded values
- Rotate keys regularly
- Use least-privilege access

### Webhook Security

- Use strong webhook secrets
- Verify webhook signatures
- Use HTTPS for webhook endpoints
- Implement rate limiting

### Code Access

- Limit repository access to necessary permissions
- Use read-only tokens where possible
- Monitor access logs
- Implement audit trails

## Performance Tuning

### Database Optimization

```sql
-- Add indexes for common queries
CREATE INDEX idx_build_failures_status ON build_failures(status);
CREATE INDEX idx_build_failures_repository ON build_failures(repository_id);
CREATE INDEX idx_fix_attempts_build_failure ON fix_attempts(build_failure_id);
```

### Caching

Enable Redis caching:

```bash
REDIS_URL=redis://localhost:6379/0
CACHE_TTL=3600  # Cache TTL in seconds
```

### Resource Limits

Set appropriate limits:

```bash
MAX_CONCURRENT_FIXES=5
SANDBOX_MEMORY_LIMIT=2g
SANDBOX_CPU_LIMIT=1
```

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Check PostgreSQL is running
   - Verify connection string
   - Check firewall settings

2. **API Key Issues**
   - Verify keys are valid
   - Check rate limits
   - Ensure proper permissions

3. **Unity Build Failures**
   - Check Unity license
   - Verify Unity version
   - Check project settings

4. **Webhook Issues**
   - Verify webhook URL
   - Check signature verification
   - Review firewall rules

### Debug Mode

Enable debug logging:

```bash
LOG_LEVEL=DEBUG
DEBUG_MODE=true
```

### Health Checks

Monitor service health:

```bash
curl http://localhost:8000/health
```

### Performance Monitoring

Use these endpoints for monitoring:

```bash
# Get system metrics
curl http://localhost:8000/api/dashboard/metrics

# Check recent build failures
curl http://localhost:8000/api/dashboard/build-failures?limit=10
```
