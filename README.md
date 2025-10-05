# Software Migration System

A production-grade demo of a containerized software migration system with automated deployment management, environment gating, and deployment time windows.

## Architecture

The system consists of three main components:

1. **Sample App** - A FastAPI web service that gets deployed to different environments
2. **Migration Manager** - API service that manages releases, deployments, and enforces deployment windows
3. **Deploy Agent** - Lightweight agent that runs on target servers to execute deployments

## Quick Start

### 1. Start the Migration Manager

```bash
# Clone and setup
git clone <your-repo>
cd migration-system

# Start the manager with default configuration
docker compose up -d manager

# The manager will be available at http://localhost:8001
# Default API token: "dev-token-123"
```

### 2. Start the Web Interface (Optional)

```bash
# Start the web interface for easy code management
python web_interface/server.py

# Open http://localhost:8080 in your browser
# This provides a GUI for check-out/check-in workflow
```

### 2. Configure Target Hosts

On each target host (test/staging/prod), run the deploy agent:

```bash
# Create deployment directory
sudo mkdir -p /opt/deploy
sudo chown $USER:$USER /opt/deploy

# Copy the app compose file
cp docker-compose.app.yml /opt/deploy/compose.yml

# Run the deploy agent
docker run -d \
  --name deploy-agent \
  --restart unless-stopped \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v /opt/deploy:/opt/deploy \
  -e MANAGER_URL=http://your-manager-host:8001 \
  -e MANAGER_API_TOKEN=your-api-token \
  -e TARGET_ENV=test \
  ghcr.io/your-org/deploy-agent:latest
```

### 3. GitHub Actions Setup

Required secrets:
- `MANAGER_URL` - URL of your migration manager
- `MANAGER_API_TOKEN` - API token for the manager

The workflows will automatically:
- Build and push images on main branch pushes
- Allow manual promotion with environment approvals

## Configuration

### Migration Manager Environment Variables

```bash
# Required
MANAGER_API_TOKEN=your-secure-token

# Optional (defaults shown)
MANAGER_HOST=0.0.0.0
MANAGER_PORT=8001
DATABASE_URL=sqlite:///./migration_manager.db

# Deployment windows (America/Anchorage timezone)
WINDOW_TEST=09:00-17:00
WINDOW_STAGING=18:00-22:00
WINDOW_PROD=02:00-05:00
TIMEZONE=America/Anchorage
```

### Deploy Agent Environment Variables

```bash
# Required
MANAGER_URL=http://manager-host:8001
MANAGER_API_TOKEN=your-api-token
TARGET_ENV=test

# Optional
COMPOSE_FILE=/opt/deploy/compose.yml
POLL_INTERVAL=15
```

## API Endpoints

### Migration Manager API

- `POST /releases` - Create a new release
- `POST /deployments` - Queue a deployment
- `GET /work?env=test&hostname=server1` - Get pending work for agent
- `POST /work/{deployment_id}/report` - Report deployment status
- `GET /deployments?env=test` - List deployments

### Code Management API

- `POST /code/checkout?user_id=john&version=latest` - Check out code for editing
- `POST /code/checkin?user_id=john&checkout_id=abc123&description=Added new feature` - Check in code changes
- `GET /code/versions` - List all code versions
- `GET /code/versions/{version}` - Get specific version info
- `GET /code/checkouts` - List active checkouts
- `POST /code/build/{version}` - Build a code version

### Sample App

- `GET /` - Returns service info and version

## Code Management Workflow

### Simple Check-Out → Edit → Check-In Process

The system provides a Git-free workflow for code management:

1. **Check Out Code**
   ```bash
   # Via API
   curl -X POST "http://localhost:8001/code/checkout?user_id=john&version=latest" \
     -H "Authorization: Bearer dev-token-123"
   
   # Via Web Interface
   # Open http://localhost:8080 and use the "Check Out Code" tab
   ```

2. **Edit Code**
   - Use the web interface to edit code directly
   - Or edit files in the provided work directory
   - No Git commands needed!

3. **Check In Code**
   ```bash
   # Via API
   curl -X POST "http://localhost:8001/code/checkin?user_id=john&checkout_id=abc123&description=Added new feature" \
     -H "Authorization: Bearer dev-token-123"
   
   # Via Web Interface
   # Use the "Check In Code" tab
   ```

4. **Deploy**
   - Build the version: `POST /code/build/{version}`
   - Deploy using the migration system

### Web Interface Features

- **Visual Code Editor**: Edit code directly in the browser
- **Version History**: View all code versions and changes
- **Active Checkouts**: See who's working on what
- **One-Click Deploy**: Deploy versions to different environments

## Test Plan

### End-to-End Testing Checklist

1. **Initial Setup**
   - [ ] Manager starts successfully with default config
   - [ ] Deploy agent connects to manager
   - [ ] GitHub Actions workflows are configured

2. **Build and Release**
   - [ ] Push to main branch triggers build
   - [ ] Image appears in GitHub Container Registry
   - [ ] Manager shows new release record
   - [ ] Image tagged with commit SHA and latest

3. **Deployment Testing**
   - [ ] Run "Promote" workflow for test environment
   - [ ] Agent receives deployment task
   - [ ] App deploys successfully
   - [ ] Endpoint returns expected version
   - [ ] Manager shows deployment as succeeded

4. **Time Window Enforcement**
   - [ ] Try to promote to prod outside window (should fail)
   - [ ] Wait for window to open
   - [ ] Promotion succeeds during window
   - [ ] Overnight windows work correctly (23:00-02:00)

5. **Rollback Testing**
   - [ ] Promote an older release_id
   - [ ] Verify app rolls back to previous version
   - [ ] Check deployment history in manager

6. **Error Handling**
   - [ ] Test with invalid API token
   - [ ] Test with network failures
   - [ ] Verify agent retries and doesn't crash
   - [ ] Check error logs are captured

### Manual Testing Commands

```bash
# Test manager API
curl -H "Authorization: Bearer dev-token-123" \
  http://localhost:8001/releases \
  -d '{"version": "test-1.0.0", "image": "ghcr.io/test/app:test-1.0.0"}'

# Check deployments
curl -H "Authorization: Bearer dev-token-123" \
  http://localhost:8001/deployments?env=test

# Test sample app
curl http://localhost:80
```

## Development

### Local Development

```bash
# Start all services locally
docker compose up -d

# Run tests
python -m pytest tests/

# Lint code
python -m flake8 .
python -m black --check .
```

### Project Structure

```
migration-system/
├── sample_app/           # Sample FastAPI application
├── migration_manager/    # Migration manager API service
├── deploy_agent/         # Deploy agent service
├── docker-compose.yml    # Local development setup
├── docker-compose.app.yml # Production app stack
├── .github/workflows/    # GitHub Actions workflows
├── tests/               # Test suite
└── README.md           # This file
```

## Security Notes

- API tokens should be strong and rotated regularly
- Deploy agents should run with minimal privileges
- Consider using HTTPS for manager communication in production
- Review and adjust deployment windows for your organization

## Troubleshooting

### Common Issues

1. **Agent can't connect to manager**
   - Check MANAGER_URL and network connectivity
   - Verify API token is correct

2. **Deployments not starting**
   - Check if current time is within deployment window
   - Verify environment name matches exactly (test/staging/prod)

3. **Docker Compose failures**
   - Ensure Docker Compose v2 is installed
   - Check file permissions on /opt/deploy/compose.yml

4. **GitHub Actions failures**
   - Verify secrets are configured correctly
   - Check GitHub Container Registry permissions

### Logs

```bash
# Manager logs
docker compose logs manager

# Agent logs
docker logs deploy-agent

# App logs
docker compose -f /opt/deploy/compose.yml logs
``` 