# Railway Deployment Guide

This guide provides step-by-step instructions for deploying the Advanced Contact Management System to Railway.

## 🚀 Quick Deployment (Recommended)

### Method 1: GitHub Integration

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin <your-github-repo-url>
   git push -u origin main
   ```

2. **Connect to Railway**
   - Visit [railway.app](https://railway.app)
   - Sign up/login with your GitHub account
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Choose your repository

3. **Automatic Detection**
   - Railway automatically detects Python application
   - Reads `requirements.txt` for dependencies
   - Uses `Procfile` for deployment configuration

4. **Deploy**
   - Click "Deploy Now"
   - Railway will build and deploy your application
   - You'll receive a public URL once deployment completes

### Method 2: Railway CLI

1. **Install Railway CLI**
   ```bash
   npm install -g @railway/cli
   ```

2. **Login to Railway**
   ```bash
   railway login
   ```

3. **Initialize Project**
   ```bash
   railway init
   ```

4. **Deploy**
   ```bash
   railway up
   ```

## 📋 Pre-deployment Checklist

### ✅ Required Files
- [x] `requirements.txt` - Python dependencies
- [x] `Procfile` - Deployment configuration
- [x] `src/main.py` - Main application file
- [x] `README.md` - Documentation
- [x] All source code files

### ✅ Configuration Verification

1. **Procfile Content**
   ```
   web: gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:$PORT src.main:socketio
   ```

2. **Main Application Configuration**
   ```python
   if __name__ == '__main__':
       port = int(os.environ.get('PORT', 5000))
       socketio.run(app, host='0.0.0.0', port=port, debug=True)
   else:
       # For production deployment with gunicorn
       application = socketio
   ```

3. **Dependencies Check**
   ```bash
   pip freeze > requirements.txt
   ```

## 🔧 Railway Configuration

### Environment Variables
Railway automatically provides:
- `PORT` - Application port (handled automatically)
- `RAILWAY_ENVIRONMENT` - Deployment environment

### Custom Environment Variables (Optional)
If you need custom environment variables:

1. **In Railway Dashboard**
   - Go to your project
   - Click "Variables" tab
   - Add environment variables as needed

2. **Common Variables**
   ```
   FLASK_ENV=production
   SECRET_KEY=your-secret-key-here
   DATABASE_URL=your-database-url (if using external DB)
   ```

## 🗄️ Database Configuration

### SQLite (Default)
- Works out of the box
- Data persists across deployments
- Suitable for small to medium applications

### PostgreSQL (Recommended for Production)
1. **Add PostgreSQL Service**
   - In Railway dashboard, click "New"
   - Select "Database" → "PostgreSQL"
   - Railway provides connection details

2. **Update Application**
   ```python
   import os
   
   # In your main.py or config file
   DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///contacts.db')
   app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
   ```

## 🌐 Domain Configuration

### Railway Subdomain (Free)
- Railway provides: `your-app-name.railway.app`
- HTTPS enabled by default
- No additional configuration needed

### Custom Domain (Pro Plan)
1. **Add Custom Domain**
   - Go to project settings
   - Click "Domains"
   - Add your custom domain

2. **DNS Configuration**
   - Add CNAME record pointing to Railway
   - Railway handles SSL certificates automatically

## 🔍 Monitoring & Logs

### View Logs
```bash
railway logs
```

### Monitor Application
- Railway dashboard provides real-time metrics
- CPU, memory, and network usage
- Request logs and error tracking

## 🚨 Troubleshooting

### Common Deployment Issues

1. **Build Failures**
   ```bash
   # Check requirements.txt
   pip freeze > requirements.txt
   
   # Verify Python version compatibility
   python --version
   ```

2. **Port Binding Issues**
   ```python
   # Ensure your app uses Railway's PORT variable
   port = int(os.environ.get('PORT', 5000))
   socketio.run(app, host='0.0.0.0', port=port)
   ```

3. **Static Files Not Loading**
   ```python
   # Verify static file configuration
   app = Flask(__name__, static_folder='static', static_url_path='/')
   ```

4. **WebRTC Connection Issues**
   - Ensure HTTPS is enabled (Railway provides this)
   - Check STUN/TURN server configuration
   - Verify browser permissions

### Debug Commands
```bash
# Check deployment status
railway status

# View recent logs
railway logs --tail

# Connect to deployed application
railway shell
```

## 📊 Performance Optimization

### Production Settings

1. **Gunicorn Configuration**
   ```
   # Procfile
   web: gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:$PORT src.main:socketio
   ```

2. **Flask Configuration**
   ```python
   app.config['DEBUG'] = False
   app.config['TESTING'] = False
   ```

3. **Database Optimization**
   ```python
   # Use connection pooling for PostgreSQL
   app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
       'pool_pre_ping': True,
       'pool_recycle': 300,
   }
   ```

## 🔄 Continuous Deployment

### Automatic Deployments
- Railway automatically deploys on git push
- Monitors your main branch
- Builds and deploys changes automatically

### Manual Deployments
```bash
# Deploy specific branch
railway up --branch feature-branch

# Deploy with custom build command
railway up --build-command "pip install -r requirements.txt"
```

## 📈 Scaling

### Vertical Scaling
- Railway automatically handles resource allocation
- Scales based on application demand
- No manual configuration required

### Horizontal Scaling (Pro Plan)
- Multiple instances for high availability
- Load balancing handled automatically
- Session persistence with Redis (optional)

## 🔐 Security Considerations

### HTTPS
- Railway provides SSL certificates automatically
- All traffic encrypted by default
- No additional configuration needed

### Environment Variables
- Store sensitive data in Railway environment variables
- Never commit secrets to version control
- Use Railway's secure variable storage

### Database Security
- Use Railway's managed PostgreSQL for production
- Enable connection encryption
- Regular automated backups

## 📞 Support

### Railway Support
- [Railway Documentation](https://docs.railway.app)
- [Railway Discord Community](https://discord.gg/railway)
- [Railway GitHub](https://github.com/railwayapp)

### Application Support
- Check application logs: `railway logs`
- Review deployment status: `railway status`
- Monitor resource usage in Railway dashboard

## ✅ Post-Deployment Verification

1. **Test Application Access**
   - Visit your Railway URL
   - Verify login/registration works
   - Test contact management features

2. **Test Real-time Features**
   - Create a room
   - Test video/voice calling
   - Verify chat functionality

3. **Cross-Network Testing**
   - Test from different networks
   - Verify WebRTC connections work
   - Check mobile compatibility

4. **Performance Testing**
   - Monitor response times
   - Check resource usage
   - Test with multiple users

## 🎉 Success!

Your Advanced Contact Management System is now deployed on Railway and accessible worldwide!

**Next Steps:**
- Share your application URL with users
- Monitor performance and usage
- Plan for future enhancements
- Set up monitoring and alerts

