# Deployment Guide

## ✅ Portable Configuration Complete!

All paths in the project are now **relative** and deployment-ready.

---

## 📦 Deployment Methods

### Method 1: Direct Deployment (Copy Entire Folder)

```bash
# On your local machine
tar -czf latex-hybrid-system.tar.gz latex-hybrid-system/

# Transfer to server
scp latex-hybrid-system.tar.gz user@server:/path/to/deploy/

# On server
tar -xzf latex-hybrid-system.tar.gz
cd latex-hybrid-system

# Install dependencies
pip install numpy pandas scikit-learn fmpy fastapi uvicorn

# Start server
python3 api/fastapi_server.py
```

### Method 2: Docker Deployment

Create `Dockerfile`:
```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Copy project files
COPY . /app/

# Install dependencies
RUN pip install --no-cache-dir numpy pandas scikit-learn fmpy fastapi uvicorn

# Expose port
EXPOSE 8000

# Run server
CMD ["python3", "api/fastapi_server.py"]
```

Build and run:
```bash
docker build -t latex-pinn .
docker run -p 8000:8000 latex-pinn
```

### Method 3: Cloud Deployment (AWS/GCP/Azure)

**Example: AWS EC2**
```bash
# 1. Upload to S3
aws s3 cp latex-hybrid-system.tar.gz s3://your-bucket/

# 2. SSH to EC2
ssh ec2-user@your-instance

# 3. Download and deploy
aws s3 cp s3://your-bucket/latex-hybrid-system.tar.gz .
tar -xzf latex-hybrid-system.tar.gz
cd latex-hybrid-system
pip3 install -r requirements.txt
python3 api/fastapi_server.py
```

---

## 🧪 Testing After Deployment

```bash
# Health check
curl http://your-server:8000/health

# Quick test
curl -X POST "http://your-server:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{"sensors":{"vibration_rms":2.0,"motor_current":15.0,"inlet_flow":450.0,"feed_temp":28.0},"chemistry":{"batch_mg":60.0,"batch_vfa":0.03,"batch_ammonia":600.0,"batch_drc_inlet":35.0}}'
```

---

## 📋 Requirements File

Create `requirements.txt`:
```txt
numpy>=1.21.0
pandas>=1.3.0
scikit-learn>=1.0.0
fmpy>=0.3.0
fastapi>=0.95.0
uvicorn>=0.21.0
```

Install with:
```bash
pip install -r requirements.txt
```

---

## 🔒 Production Considerations

### 1. Environment Variables
Update `api/fastapi_server.py` to support configuration:
```python
import os
PORT = int(os.getenv("PORT", 8000))
HOST = os.getenv("HOST", "0.0.0.0")
```

### 2. HTTPS/SSL
Use nginx as reverse proxy:
```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:8000;
    }
}
```

### 3. Process Management (systemd)
Create `/etc/systemd/system/latex-pinn.service`:
```ini
[Unit]
Description=Latex PINN API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/latex-hybrid-system
ExecStart=/usr/bin/python3 api/fastapi_server.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable service:
```bash
sudo systemctl enable latex-pinn
sudo systemctl start latex-pinn
```

---

## ✅ Verification Checklist

- [ ] All paths are relative
- [ ] Dependencies installed
- [ ] Health endpoint responds
- [ ] Prediction endpoint works
- [ ] Model file loaded correctly
- [ ] Firewall allows port 8000
- [ ] (Optional) HTTPS configured
- [ ] (Optional) Process manager configured

---

## 🚀 Your Project is Deployment-Ready!

The system can now be deployed to **any environment** without path modifications.
