#!/usr/bin/env python3

import requests
import json
import hmac
import hashlib
import sys

def test_github_webhook():
    url = "http://localhost:8000/api/webhooks/github"
    
    payload = {
        "action": "completed",
        "workflow_run": {
            "conclusion": "failure",
            "head_branch": "main",
            "head_commit": {
                "id": "abc123def456"
            },
            "logs_url": "https://github.com/test/repo/actions/runs/123"
        },
        "repository": {
            "owner": {
                "login": "test"
            },
            "name": "repo"
        }
    }
    
    payload_json = json.dumps(payload)
    signature = hmac.new(
        b"your-webhook-secret",
        payload_json.encode(),
        hashlib.sha256
    ).hexdigest()
    
    headers = {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": f"sha256={signature}"
    }
    
    response = requests.post(url, data=payload_json, headers=headers)
    print(f"GitHub webhook test: {response.status_code}")
    print(response.json())

def test_gitlab_webhook():
    url = "http://localhost:8000/api/webhooks/gitlab"
    
    payload = {
        "object_kind": "pipeline",
        "object_attributes": {
            "status": "failed",
            "ref": "main",
            "sha": "abc123def456",
            "web_url": "https://gitlab.com/test/repo/-/pipelines/123"
        },
        "project": {
            "namespace": "test",
            "name": "repo"
        }
    }
    
    headers = {
        "Content-Type": "application/json",
        "X-Gitlab-Token": "your-webhook-secret"
    }
    
    response = requests.post(url, json=payload, headers=headers)
    print(f"GitLab webhook test: {response.status_code}")
    print(response.json())

def test_dashboard_api():
    base_url = "http://localhost:8000/api/dashboard"
    
    # Test metrics
    response = requests.get(f"{base_url}/metrics")
    print(f"Metrics: {response.status_code}")
    print(response.json())
    
    # Test build failures
    response = requests.get(f"{base_url}/build-failures")
    print(f"Build failures: {response.status_code}")
    print(response.json())

if __name__ == "__main__":
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
        if test_type == "github":
            test_github_webhook()
        elif test_type == "gitlab":
            test_gitlab_webhook()
        elif test_type == "dashboard":
            test_dashboard_api()
        else:
            print("Usage: python3 test-webhook.py [github|gitlab|dashboard]")
    else:
        print("Testing all endpoints...")
        test_github_webhook()
        print("\n" + "="*50 + "\n")
        test_gitlab_webhook()
        print("\n" + "="*50 + "\n")
        test_dashboard_api()
