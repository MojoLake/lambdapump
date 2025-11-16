#!/bin/bash

# Exit on any error
set -e

# Color codes for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
VPS_HOST="206.189.53.159"
VPS_USER="root"
BACKEND_DIR="/root/GoboBarrel/backend"
FRONTEND_DIR="/root/GoboBarrel/frontend"
BACKEND_PM2_NAME="backend"
FRONTEND_PM2_NAME="frontend"
BACKEND_PORT=8000
FRONTEND_PORT=3000

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Full Stack Deployment Script${NC}"
echo -e "${BLUE}  Deploying to: ${VPS_USER}@${VPS_HOST}${NC}"
echo -e "${BLUE}========================================${NC}"

# Test SSH connection
echo -e "${GREEN}[1/9]${NC} Testing SSH connection..."
if ! ssh -o ConnectTimeout=10 "${VPS_USER}@${VPS_HOST}" "echo 'Connection successful'" > /dev/null 2>&1; then
    echo -e "${RED}Failed to connect to VPS. Please check your SSH configuration.${NC}"
    exit 1
fi
echo -e "${BLUE}✓ SSH connection verified${NC}"

echo ""
echo -e "${YELLOW}=== BACKEND DEPLOYMENT ===${NC}"

# Backend: Navigate
echo -e "${GREEN}[2/9]${NC} Navigating to backend directory on VPS..."
ssh "${VPS_USER}@${VPS_HOST}" "cd ${BACKEND_DIR} && pwd" || { 
    echo -e "${RED}Failed to navigate to ${BACKEND_DIR}${NC}"
    exit 1
}

# Backend: Pull
echo -e "${GREEN}[3/9]${NC} Pulling latest backend code from git..."
ssh "${VPS_USER}@${VPS_HOST}" "cd ${BACKEND_DIR} && git pull" || { 
    echo -e "${RED}Failed to pull backend code from git${NC}"
    exit 1
}

# Backend: Install dependencies
echo -e "${GREEN}[4/9]${NC} Installing backend dependencies with uv..."
ssh "${VPS_USER}@${VPS_HOST}" "cd ${BACKEND_DIR} && /root/.local/bin/uv sync" || { 
    echo -e "${RED}Failed to install backend dependencies${NC}"
    exit 1
}

# Backend: Restart pm2
echo -e "${GREEN}[5/9]${NC} Managing backend pm2 process..."
ssh "${VPS_USER}@${VPS_HOST}" << 'EOF'
    export PATH="/root/.nvm/versions/node/v20.19.5/bin:$PATH"
    cd /root/GoboBarrel/backend
    
    # Check if pm2 process exists
    if pm2 describe backend > /dev/null 2>&1; then
        echo "Reloading existing backend pm2 process..."
        pm2 reload backend
    else
        echo "Starting new backend pm2 process..."
        pm2 start "/root/.local/bin/uv run uvicorn main:app --host 0.0.0.0 --port 8000" --name backend
        pm2 save
    fi
EOF

if [ $? -ne 0 ]; then
    echo -e "${RED}Failed to manage backend pm2 process${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}=== FRONTEND DEPLOYMENT ===${NC}"

# Frontend: Navigate
echo -e "${GREEN}[6/9]${NC} Navigating to frontend directory on VPS..."
ssh "${VPS_USER}@${VPS_HOST}" "cd ${FRONTEND_DIR} && pwd" || { 
    echo -e "${RED}Failed to navigate to ${FRONTEND_DIR}${NC}"
    exit 1
}

# Frontend: Pull
echo -e "${GREEN}[7/9]${NC} Pulling latest frontend code from git..."
ssh "${VPS_USER}@${VPS_HOST}" "cd ${FRONTEND_DIR} && git pull" || { 
    echo -e "${RED}Failed to pull frontend code from git${NC}"
    exit 1
}

# Frontend: Install dependencies
echo -e "${GREEN}[8/9]${NC} Installing frontend dependencies..."
ssh "${VPS_USER}@${VPS_HOST}" "export PATH=\"/root/.nvm/versions/node/v20.19.5/bin:\$PATH\" && cd ${FRONTEND_DIR} && npm install" || { 
    echo -e "${RED}Failed to install frontend dependencies${NC}"
    exit 1
}

# Frontend: Build
echo -e "${GREEN}[8/9]${NC} Building Next.js application..."
ssh "${VPS_USER}@${VPS_HOST}" "export PATH=\"/root/.nvm/versions/node/v20.19.5/bin:\$PATH\" && cd ${FRONTEND_DIR} && npm run build" || { 
    echo -e "${RED}Failed to build frontend application${NC}"
    exit 1
}

# Frontend: Restart pm2
echo -e "${GREEN}[9/9]${NC} Managing frontend pm2 process..."
ssh "${VPS_USER}@${VPS_HOST}" << 'EOF'
    export PATH="/root/.nvm/versions/node/v20.19.5/bin:$PATH"
    cd /root/GoboBarrel/frontend
    
    # Check if pm2 process exists
    if pm2 describe frontend > /dev/null 2>&1; then
        echo "Reloading existing frontend pm2 process..."
        pm2 reload frontend
    else
        echo "Starting new frontend pm2 process..."
        pm2 start npm --name frontend -- start -- -p 3000
        pm2 save
    fi
    
    echo ""
    echo "Current pm2 status:"
    pm2 list
EOF

if [ $? -eq 0 ]; then
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${GREEN}✓ Full stack deployment completed!${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo -e "${YELLOW}Backend:${NC}  http://${VPS_HOST}:${BACKEND_PORT}"
    echo -e "${YELLOW}Frontend:${NC} http://${VPS_HOST}:${FRONTEND_PORT}"
    echo ""
    echo -e "Useful commands:"
    echo -e "  ${BLUE}Status:${NC}   ssh ${VPS_USER}@${VPS_HOST} 'pm2 status'"
    echo -e "  ${BLUE}Logs:${NC}     ssh ${VPS_USER}@${VPS_HOST} 'pm2 logs [backend|frontend]'"
    echo -e "  ${BLUE}Restart:${NC}  ssh ${VPS_USER}@${VPS_HOST} 'pm2 restart [backend|frontend]'"
    echo -e "${BLUE}========================================${NC}"
else
    echo -e "${RED}Failed to manage frontend pm2 process${NC}"
    exit 1
fi

