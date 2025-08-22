# MQTT Terminal Manager

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://www.python.org/)
[![Vue](https://img.shields.io/badge/Vue-3.x-green)](https://vuejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-teal)](https://fastapi.tiangolo.com/)

A modern, web-based MQTT/RabbitMQ management system built with FastAPI and Vue 3. This platform provides comprehensive tools for managing message queues, monitoring real-time message flows, and analyzing message patterns.

## ✨ Features

### Core Functionality
- 🔐 **Multi-Environment Support** - Seamlessly switch between test and production environments
- 📬 **Message Management** - Publish, subscribe, and monitor MQTT messages in real-time
- 📊 **Data Analytics** - Multi-dimensional analysis and statistics of message patterns
- 🎯 **Topic Management** - Create, edit, and organize message topics with structured paths
- 🔄 **Real-time Monitoring** - Live message flow visualization and status tracking
- 📈 **Performance Metrics** - System overview with queue statistics and node monitoring

### Advanced Features
- 🤖 **Task Orchestration** - Terminal task management with status tracking
- 📱 **WebSocket Support** - Real-time bidirectional communication
- 🔍 **Message Filtering** - Advanced search and filter capabilities
- 📤 **Bulk Operations** - Batch message publishing and queue management
- 🎨 **Modern UI** - Clean, responsive interface built with Element Plus
- 🐳 **Docker Ready** - Containerized deployment with Docker Compose

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 16+
- MySQL 5.7+
- RabbitMQ 3.x with Management Plugin
- Docker & Docker Compose (optional)

### Installation

#### 1. Clone the repository
```bash
git clone https://github.com/yourusername/mqtt-terminal-manager.git
cd mqtt-terminal-manager
```

#### 2. Set up environment variables
```bash
cp .env.example .env
# Edit .env with your configuration
```

#### 3. Backend Setup
```bash
cd backend
pip install -r requirements.txt

# Run database migrations
python -c "from database import create_tables; create_tables()"

# Start the backend server
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

#### 4. Frontend Setup
```bash
cd frontend
npm install
# or using pnpm
pnpm install

# Start development server
npm run dev
```

Access the application at `http://localhost:3000`

### 🐳 Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d --build

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## 📁 Project Structure

```
mqtt-terminal-manager/
├── backend/                 # FastAPI backend application
│   ├── app.py              # Main application entry
│   ├── api.py              # RabbitMQ API client
│   ├── models.py           # Pydantic models
│   ├── database.py         # Database models and connection
│   ├── config.py           # Configuration management
│   ├── routes/             # API route modules
│   └── requirements.txt    # Python dependencies
│
├── frontend/               # Vue 3 frontend application
│   ├── src/
│   │   ├── views/         # Page components
│   │   ├── components/    # Reusable components
│   │   ├── services/      # API services
│   │   ├── router.js      # Vue Router configuration
│   │   └── store.js       # Pinia state management
│   ├── package.json       # Node.js dependencies
│   └── vite.config.js     # Vite configuration
│
├── docker-compose.yml      # Docker Compose configuration
├── .env.example           # Environment variables template
└── LICENSE                # MIT License
```

## 🔧 Configuration

### Environment Variables

Key configuration options in `.env`:

```env
# Database
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/mqtt_db

# RabbitMQ
RABBITMQ_HOST=localhost
RABBITMQ_USERNAME=guest
RABBITMQ_PASSWORD=guest
RABBITMQ_MQTT_PORT=1883
RABBITMQ_MGMT_PORT=15672

# JWT
JWT_SECRET_KEY=your-secret-key
JWT_EXPIRATION_TIME_MINUTES=30

# Monitoring Services
ENABLE_TOPIC_STATUS_SERVICE=true
ENABLE_ALL_TOPIC_MONITORING=true
```

## 📚 API Documentation

Once the backend is running, access the interactive API documentation:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Key API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | User authentication |
| GET | `/api/topics` | List all topics |
| POST | `/api/mqtt/publish` | Publish MQTT message |
| GET | `/api/overview` | System overview stats |
| GET | `/api/queues` | List all queues |
| POST | `/api/messages/publish` | Publish to exchange |

## 🎯 Use Cases

- **IoT Device Management** - Monitor and control IoT devices through MQTT
- **Microservices Communication** - Message-based service orchestration
- **Real-time Monitoring** - Track system events and alerts
- **Task Distribution** - Distribute and monitor distributed tasks
- **Message Analytics** - Analyze message patterns and trends

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- UI powered by [Vue 3](https://vuejs.org/) and [Element Plus](https://element-plus.org/)
- Message broker: [RabbitMQ](https://www.rabbitmq.com/)
- MQTT protocol implementation via [Paho MQTT](https://pypi.org/project/paho-mqtt/)

## 📧 Contact

For questions and support, please open an issue in the GitHub repository.

## 🚧 Roadmap

- [ ] Kubernetes Helm charts
- [ ] Prometheus metrics integration
- [ ] Multi-language support (i18n)
- [ ] Plugin system for custom extensions
- [ ] GraphQL API support
- [ ] Advanced message routing rules
- [ ] Machine learning-based anomaly detection
- [ ] Mobile application

---

**Note**: This project is under active development. Features and APIs may change.