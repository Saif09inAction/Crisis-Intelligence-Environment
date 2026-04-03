# Crisis Intelligence Environment

Production-grade OpenEnv-compatible disaster response simulation with corrupted data cleaning, priority assignment, and resource allocation optimization.

## 🎯 Overview

The **Crisis Intelligence Environment (CIE)** is an RL environment where agents must:
1. **Receive corrupted disaster data** (30% corruption rate)
2. **Clean and normalize data** (handle typos, missing values, garbled data)
3. **Assign priorities** (multi-factor weighted scoring)
4. **Allocate resources optimally** (budget-constrained decision-making)
5. **Maximize reward** (lives saved + efficiency metrics)

## 🚀 Quick Start

### Installation
```bash
pip install -r crisis_env/server/requirements.txt
```

### Run Server
```bash
uvicorn crisis_env.server.app:app --host 0.0.0.0 --port 7860 --reload
```

### Run Baseline Agent
```bash
export OPENAI_API_KEY="sk-..."
python crisis_env/inference.py
```

## 📋 Project Structure

```
crisis_env/
├── models.py                              # Data models
├── inference.py                           # Baseline agent
├── openenv.yaml                           # OpenEnv config
├── server/
│   ├── app.py                            # FastAPI server
│   ├── crisis_env_environment.py         # Environment logic
│   ├── requirements.txt                  # Dependencies
│   └── Dockerfile                        # Production Docker
```

## 📊 Environment Specifications

| Parameter | Value |
|-----------|-------|
| Initial Budget | $500,000 |
| Max Steps | 5-8 |
| Data Corruption | 30% severity, 25% population |
| Locations | 5 major cities |
| Disaster Types | 4 types |
| Reward Range | [-1.0, 1.0] |

## 🎓 API Endpoints

- `POST /reset` - Initialize episode
- `POST /step` - Execute action, get reward
- `GET /health` - Health check
- `GET /state` - Current state

## 🐳 Docker

```bash
docker build -t crisis-env:latest -f crisis_env/server/Dockerfile .
docker run -p 7860:7860 crisis-env:latest
```

## ✅ Features

- ✅ Production-ready FastAPI server
- ✅ Realistic crisis simulation
- ✅ Smart data cleaning
- ✅ OpenAI GPT integration
- ✅ Docker & HF Spaces ready

## 📝 License

BSD-3-Clause
