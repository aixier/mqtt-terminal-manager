FROM python:3.9-slim

WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production \
    RABBITMQ_HOST=8.130.13.226 \
    RABBITMQ_USERNAME=admin \
    RABBITMQ_PASSWORD=admin20250110 \
    ENABLE_TOPIC_STATUS_SERVICE=true \
    ENABLE_ALL_TOPIC_MONITORING=true

# Install dependencies first to leverage Docker cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 安装FastAPI和Uvicorn
RUN pip install --no-cache-dir uvicorn[standard]

# Copy application code
COPY . .

# Create a non-root user for security
RUN useradd -m appuser
USER appuser

# Expose port (adjust if needed based on your app)
EXPOSE 8000

# Command to run the application with Uvicorn
# 使用shell形式的CMD，以便能够使用环境变量#############################################
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port 8000 --log-level info"] 