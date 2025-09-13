# API Documentation

The Autonomous Build-to-Fix Agent provides a REST API for managing build failures and automated fixes.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, the API uses webhook secrets for authentication. Future versions will support API keys.

## Endpoints

### Health Check

#### GET /

Returns basic API information.

**Response:**
```json
{
  "message": "Autonomous Build-to-Fix Agent API",
  "version": "1.0.0"
}
```

#### GET /health

Returns the health status of the service.

**Response:**
```json
{
  "status": "healthy",
  "service": "build-fix-agent"
}
```

### Webhooks

#### POST /api/webhooks/github

Processes GitHub webhook events for build failures.

**Headers:**
- `X-Hub-Signature-256`: GitHub webhook signature

**Request Body:** GitHub webhook payload

**Response:**
```json
{
  "status": "processed",
  "build_failure_id": 123
}
```

#### POST /api/webhooks/gitlab

Processes GitLab webhook events for build failures.

**Headers:**
- `X-Gitlab-Token`: GitLab webhook token

**Request Body:** GitLab webhook payload

**Response:**
```json
{
  "status": "processed",
  "build_failure_id": 123
}
```

#### GET /api/webhooks/status/{build_failure_id}

Gets the status of a build failure.

**Response:**
```json
{
  "id": 123,
  "status": "pending",
  "repository": "owner/repo",
  "branch": "main",
  "commit_sha": "abc123",
  "created_at": "2024-01-01T00:00:00Z",
  "fix_attempts": 0
}
```

### Dashboard

#### GET /api/dashboard/build-failures

Lists build failures with optional filtering.

**Query Parameters:**
- `status` (optional): Filter by status (`pending`, `fixing`, `fixed`, `failed`)
- `repository` (optional): Filter by repository name
- `limit` (optional): Number of results (default: 50, max: 100)
- `offset` (optional): Number of results to skip (default: 0)

**Response:**
```json
{
  "build_failures": [
    {
      "id": 123,
      "repository": "owner/repo",
      "branch": "main",
      "commit_sha": "abc123",
      "failure_type": "build",
      "status": "pending",
      "created_at": "2024-01-01T00:00:00Z",
      "fix_attempts_count": 0,
      "has_pr": false
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

#### GET /api/dashboard/metrics

Gets system metrics and statistics.

**Response:**
```json
{
  "build_failures": {
    "total": 100,
    "pending": 5,
    "fixing": 2,
    "fixed": 80,
    "failed": 13
  },
  "fix_attempts": {
    "total": 150,
    "successful": 120,
    "success_rate": 80.0
  },
  "pull_requests": {
    "total": 80,
    "merged": 75,
    "merge_rate": 93.75
  }
}
```

#### GET /api/dashboard/build-failures/{build_failure_id}

Gets detailed information about a specific build failure.

**Response:**
```json
{
  "id": 123,
  "repository": "owner/repo",
  "branch": "main",
  "commit_sha": "abc123",
  "failure_type": "build",
  "error_log": "Build failed...",
  "parsed_errors": {
    "errors": [
      {
        "type": "compilation_error",
        "message": "error CS1001: Identifier expected"
      }
    ],
    "error_types": ["compilation_error"],
    "total_errors": 1
  },
  "status": "pending",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "fix_attempts": []
}
```

#### POST /api/dashboard/build-failures/{build_failure_id}/fix

Attempts to fix a build failure.

**Response:**
```json
{
  "success": true,
  "fix_description": "Fixed missing semicolon in PlayerController.cs",
  "files_changed": ["Assets/Scripts/PlayerController.cs"],
  "validation_log": "Build successful"
}
```

#### POST /api/dashboard/build-failures/{build_failure_id}/create-pr

Creates a pull request for a fixed build failure.

**Response:**
```json
{
  "success": true,
  "pr_number": 42,
  "pr_url": "https://github.com/owner/repo/pull/42",
  "pull_request_id": 456
}
```

#### GET /api/dashboard/build-failures/{build_failure_id}/pr-summary

Gets pull request summary for a build failure.

**Response:**
```json
{
  "success": true,
  "build_failure_id": 123,
  "repository": "owner/repo",
  "branch": "main",
  "status": "fixed",
  "pull_requests": [
    {
      "id": 456,
      "pr_number": 42,
      "pr_url": "https://github.com/owner/repo/pull/42",
      "title": "fix: resolve build failure in PlayerController.cs",
      "status": "open",
      "created_at": "2024-01-01T00:00:00Z",
      "merged_at": null
    }
  ]
}
```

## Error Responses

All endpoints may return error responses in the following format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

Common HTTP status codes:
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication failed
- `404 Not Found`: Resource not found
- `422 Unprocessable Entity`: Validation error
- `500 Internal Server Error`: Server error

## Rate Limiting

The API implements rate limiting to prevent abuse:
- Webhook endpoints: 100 requests per minute
- Dashboard endpoints: 1000 requests per minute

Rate limit headers are included in responses:
- `X-RateLimit-Limit`: Request limit per window
- `X-RateLimit-Remaining`: Remaining requests in current window
- `X-RateLimit-Reset`: Time when the rate limit resets

## Webhook Security

Webhooks use signature verification for security:

### GitHub Webhooks

GitHub sends a signature in the `X-Hub-Signature-256` header. The signature is calculated as:

```
HMAC-SHA256(payload, webhook_secret)
```

### GitLab Webhooks

GitLab sends a token in the `X-Gitlab-Token` header. This token should match your configured webhook secret.

## Examples

### Setting up GitHub Webhook

1. Go to your repository settings
2. Navigate to "Webhooks"
3. Add webhook with URL: `https://your-domain.com/api/webhooks/github`
4. Set content type to `application/json`
5. Select events: "Workflow runs"
6. Set secret to your `WEBHOOK_SECRET`

### Setting up GitLab Webhook

1. Go to your project settings
2. Navigate to "Webhooks"
3. Add webhook with URL: `https://your-domain.com/api/webhooks/gitlab`
4. Set secret token to your `WEBHOOK_SECRET`
5. Select events: "Pipeline events"

### Monitoring Build Failures

```bash
# Get all pending build failures
curl "http://localhost:8000/api/dashboard/build-failures?status=pending"

# Get metrics
curl "http://localhost:8000/api/dashboard/metrics"

# Attempt to fix a build failure
curl -X POST "http://localhost:8000/api/dashboard/build-failures/123/fix"
```
