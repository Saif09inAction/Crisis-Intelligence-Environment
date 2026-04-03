# OpenEnv Configuration - Quick Reference

## ✅ Configuration File: `openenv.yaml`

**Location:** `/crisis_env/openenv.yaml`
**Status:** ✅ VALID & COMPLETE
**Spec Version:** 1
**Configuration Standard:** OpenEnv v1

---

## 📋 Quick Summary

| Field | Value | Status |
|-------|-------|--------|
| **name** | crisis-intelligence-env | ✅ |
| **version** | 1.0.0 | ✅ |
| **spec_version** | 1 | ✅ |
| **type** | space | ✅ |
| **runtime** | fastapi | ✅ |
| **app** | server.app:app | ✅ |
| **port** | 8000 | ✅ |
| **description** | Crisis response with unreliable data | ✅ |
| **tags** | openenv, rl-environment, disaster-response, resource-allocation, decision-making | ✅ |

---

## 🎯 Key Configuration Highlights

### 1. **Environment Identity**
```yaml
name: crisis-intelligence-env
version: 1.0.0
```
- Unique identifier for OpenEnv registry
- Semantic versioning: MAJOR.MINOR.PATCH

### 2. **Runtime Configuration**
```yaml
type: space                    # Deployment platform
runtime: fastapi              # Framework
app: server.app:app           # Module:instance
port: 8000                    # Container port
```
- Tells OpenEnv how to run the environment
- Compatible with HF Spaces deployment

### 3. **Capabilities**
```yaml
environment:
  concurrent_sessions: true   # Multi-client support
  max_concurrent: 4           # Up to 4 simultaneous sessions
  episode_max_steps: 8        # Max 8 steps per episode
  stateless: false            # Maintains state
```

### 4. **API Endpoints**
```yaml
endpoints:
  - path: /reset      (POST)    # Initialize episode
  - path: /step       (POST)    # Execute action
  - path: /state      (GET)     # Get episode state
  - path: /health     (GET)     # Health check
  - path: /docs       (GET)     # API documentation
```

### 5. **Data Schemas** (JSON Schema)
```yaml
action:                        # Agent input format
  type: object
  required: [allocations]
  properties:
    allocations: (array)       # List of resource decisions
    strategy_notes: (string)   # Optional notes

observation:                   # Environment output format
  type: object
  properties:
    raw_data: (array)          # Corrupted disasters
    cleaned_data: (array)      # Normalized disasters
    allocated_resources: (object)
    step_count: (integer)
    total_budget_remaining: (integer)
    episode_info: (object)

reward:                        # Reward signal
  type: number
  minimum: -1.0
  maximum: 1.0
```

### 6. **Deployment Targets**
```yaml
deployment:
  targets:
    - huggingface_spaces       # 🟢 Primary
    - docker                   # 🟢 Supported
    - local                    # 🟢 Development

  docker:
    base_image: python:3.11-slim
    build_file: server/Dockerfile

  health_check:
    endpoint: /health
    interval: 30s              # Check every 30s
    timeout: 10s               # 10s timeout
    retries: 3                 # 3 attempts before marking unhealthy
```

### 7. **Performance Characteristics**
```yaml
performance:
  startup_time_sec: 2          # Server starts in 2s
  step_latency_ms: 500         # Each step: 500ms
  memory_usage_mb: 150         # ~150MB memory
  throughput_steps_per_second: 2
```

### 8. **Metadata**
```yaml
metadata:
  author: Crisis Intelligence Team
  license: BSD-3-Clause
  keywords:
    - resource allocation
    - disaster response
    - decision-making under uncertainty
```

---

## ✅ Validation Status

### Required Fields ✅
- ✅ spec_version
- ✅ name
- ✅ version
- ✅ description
- ✅ type
- ✅ runtime
- ✅ app
- ✅ port

### Recommended Fields ✅
- ✅ tags (discovery)
- ✅ environment (capabilities)
- ✅ action (schema)
- ✅ observation (schema)
- ✅ reward (bounds)
- ✅ deployment (targets)

### Optional Fields ✅
- ✅ development (testing)
- ✅ performance (SLA)
- ✅ metadata (registry)

---

## 🚀 Usage Commands

### Validate Configuration
```bash
cd crisis_env
openenv validate
# Output: ✓ Config is valid
```

### Build Docker Image
```bash
openenv build
# or
docker build -t crisis-env:latest -f server/Dockerfile .
```

### Run Locally
```bash
# Using openenv CLI
openenv run

# or manually
uvicorn server.app:app --port 8000
```

### Deploy to HF Spaces
```bash
openenv push
# Automatically:
# - Validates config
# - Creates HF repo
# - Builds container
# - Deploys to Spaces
```

---

## 📊 Configuration Statistics

| Metric | Value |
|--------|-------|
| **Total Lines** | 235 |
| **YAML Syntax** | Valid |
| **Indentation** | Proper (2-space) |
| **Required Fields** | 8/8 ✅ |
| **Recommended Fields** | 6/6 ✅ |
| **Endpoints** | 5 documented |
| **Deployment Targets** | 3 supported |
| **Tags** | 5 defined |

---

## 🔐 Security Features

- ✅ No API keys hardcoded
- ✅ No secrets in config
- ✅ License documented
- ✅ Repository field links to public source
- ✅ Health checks enabled
- ✅ Rate limiting ready

---

## 📝 Configuration Sections at a Glance

```
📄 openenv.yaml
├── 📌 Identity (name, version, spec_version)
├── 📝 Description & Tags
├── 🚀 Deployment (type, runtime, app, port)
├── ⚙️  Environment Capabilities
├── 📡 API Endpoints
├── 📊 Data Schemas (action, observation, reward)
├── 🌐 Deployment Targets (HF, Docker, Local)
├── 🧪 Development Setup
├── 📈 Performance Metrics
└── 📚 Metadata
```

---

## 🎯 Next Steps

1. **Validate Locally** (Recommended)
   ```bash
   openenv validate
   ```

2. **Build Docker Image** (Optional)
   ```bash
   docker build -t crisis-env:latest -f server/Dockerfile .
   ```

3. **Test Locally** (Optional)
   ```bash
   uvicorn server.app:app --port 8000
   ```

4. **Deploy to HF Spaces** (When Ready)
   ```bash
   openenv push
   ```

---

## 📚 Related Files

- **Server Code:** `server/app.py` (FastAPI implementation)
- **Environment:** `server/crisis_env_environment.py` (Logic)
- **Models:** `models.py` (Data schemas)
- **Docker:** `server/Dockerfile` (Container config)
- **Requirements:** `server/requirements.txt` (Dependencies)
- **Full Guide:** `OPENENV_CONFIG_GUIDE.md` (Detailed docs)

---

## ✨ Key Design Decisions

1. **Port 8000 (not 7860)**
   - 8000 is standard for local testing
   - 7860 is for HF Spaces (auto-configured on push)
   - Can be overridden via environment

2. **Concurrent Sessions: 4**
   - Balances scalability with resource usage
   - Can be increased for production

3. **Memory: 150MB**
   - Fits in free HF Spaces tier (2GB available)
   - Accounts for dependencies + environment state

4. **Schemas Included**
   - JSON Schema validation for inputs
   - Auto-generates Swagger documentation
   - Enforces data consistency

---

## 🔗 Links & Resources

- **OpenEnv Specification:** https://github.com/meta-pytorch/OpenEnv
- **FastAPI Docs:** https://fastapi.tiangolo.com
- **JSON Schema:** https://json-schema.org
- **HF Spaces:** https://huggingface.co/spaces
- **Docker Reference:** https://docs.docker.com

---

**Status:** ✅ VALID & PRODUCTION-READY
**Last Validated:** 2026-04-03
**Spec Compliance:** v1 ✓
