# Deployment Guide

This guide provides step-by-step instructions for deploying the Software Migration System.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose v2
- GitHub account with repository access
- Target servers with Docker and Docker Compose installed

## 1. Local Development Setup

### Start the Migration Manager

```bash
# Clone the repository
git clone <your-repo-url>
cd migration-system

# Start the migration manager
docker compose up -d manager

# Verify it's running
curl http://localhost:8001/
```

### Test the System

```bash
# Run the local test script
python scripts/test_local.py

# Or test manually
curl -H "Authorization: Bearer dev-token-123" \
  http://localhost:8001/releases \
  -d '{"version": "test-1.0.0", "image": "ghcr.io/test/app:test-1.0.0"}'
```

## 2. GitHub Repository Setup

### Configure Secrets

Go to your GitHub repository → Settings → Secrets and variables → Actions and add:

- `MANAGER_URL`: URL of your migration manager (e.g., `http://your-manager-host:8001`)
- `MANAGER_API_TOKEN`: API token for the manager (e.g., `your-secure-token`)

### Configure Environments

Go to Settings → Environments and create:

1. **test** environment (no protection rules)
2. **staging** environment with protection rules:
   - Required reviewers: Add your team members
   - Wait timer: 0 minutes
3. **prod** environment with protection rules:
   - Required reviewers: Add senior team members
   - Wait timer: 5 minutes (optional)

## 3. Target Server Setup

### Prepare Each Target Server

```bash
# Create deployment directory
sudo mkdir -p /opt/deploy
sudo chown $USER:$USER /opt/deploy

# Copy the app compose file
cp docker-compose.app.yml /opt/deploy/compose.yml

# Create deploy agent configuration
cat > /opt/deploy/agent.env << EOF
MANAGER_URL=http://your-manager-host:8001
MANAGER_API_TOKEN=your-api-token
TARGET_ENV=test  # Change for each environment
COMPOSE_FILE=/opt/deploy/compose.yml
POLL_INTERVAL=15
EOF
```

### Start the Deploy Agent

```bash
# Build the deploy agent image
docker build -t deploy-agent ./deploy_agent

# Run the deploy agent
docker run -d \
  --name deploy-agent \
  --restart unless-stopped \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v /opt/deploy:/opt/deploy \
  --env-file /opt/deploy/agent.env \
  deploy-agent
```

### Verify Agent Setup

```bash
# Check agent logs
docker logs deploy-agent

# Check if agent can connect to manager
curl -H "Authorization: Bearer your-api-token" \
  "http://your-manager-host:8001/work?env=test&hostname=$(hostname)"
```

## 4. First Deployment

### 1. Push to Main Branch

```bash
git add .
git commit -m "Initial commit"
git push origin main
```

This triggers the build workflow which:
- Builds the sample app image
- Pushes to GitHub Container Registry
- Creates a release record in the manager

### 2. Promote to Test Environment

1. Go to Actions → Promote Release
2. Click "Run workflow"
3. Enter:
   - Release ID: `1` (first release)
   - Environment: `test`
4. Click "Run workflow"

### 3. Verify Deployment

```bash
# Check deployment status
curl -H "Authorization: Bearer your-api-token" \
  "http://your-manager-host:8001/deployments?env=test"

# Test the deployed app
curl http://your-test-server:80/
```

## 5. Production Deployment

### 1. Promote to Staging

1. Go to Actions → Promote Release
2. Enter release ID and select `staging`
3. Wait for approval and completion

### 2. Promote to Production

1. Go to Actions → Promote Release
2. Enter release ID and select `prod`
3. Wait for approval
4. Deployment will execute during the configured window (02:00-05:00 Alaska time)

## 6. Monitoring and Troubleshooting

### Check Manager Status

```bash
# View all releases
curl -H "Authorization: Bearer your-api-token" \
  http://your-manager-host:8001/releases

# View deployment windows
curl -H "Authorization: Bearer your-api-token" \
  http://your-manager-host:8001/windows

# View recent deployments
curl -H "Authorization: Bearer your-api-token" \
  http://your-manager-host:8001/deployments
```

### Check Agent Status

```bash
# View agent logs
docker logs deploy-agent

# Check agent connectivity
docker exec deploy-agent python -c "
import requests
response = requests.get('http://your-manager-host:8001/')
print(f'Status: {response.status_code}')
"
```

### Common Issues

1. **Agent can't connect to manager**
   - Check network connectivity
   - Verify API token
   - Check manager is running

2. **Deployments not starting**
   - Check deployment window is open
   - Verify environment name matches exactly
   - Check for pending deployments

3. **Docker Compose failures**
   - Ensure Docker Compose v2 is installed
   - Check file permissions on compose file
   - Verify image exists in registry

## 7. Rollback Procedure

To rollback to a previous version:

1. Go to Actions → Promote Release
2. Enter the release ID of the previous version
3. Select the target environment
4. Wait for approval and deployment

## 8. Security Considerations

- Use strong API tokens and rotate regularly
- Consider using HTTPS for manager communication
- Review deployment windows for your organization
- Monitor agent logs for suspicious activity
- Use separate tokens for different environments

## 9. Scaling Considerations

- The manager can handle multiple agents per environment
- Consider using a load balancer for the manager in production
- Database can be migrated to PostgreSQL for better performance
- Add monitoring and alerting for production deployments 