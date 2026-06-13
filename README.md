# AI Helm Chart Generator ⎈🤖

A CLI tool that converts Docker Compose files to Helm charts using AI (Ollama). Perfect for migrating from Docker Compose to Kubernetes.

## What It Does

1. **Parses** docker-compose.yml into structured data
2. **Generates** Helm chart templates (Chart.yaml, values.yaml, templates/)
3. **Enhances** with AI for production-ready charts
4. **Outputs** complete Helm chart directory

## Quick Start

```bash
# Convert with AI enhancement
python src/main.py docker-compose.yml

# Template only (no AI)
python src/main.py docker-compose.yml --template

# Specify chart name and output
python src/main.py docker-compose.yml --name myapp --output ./chart
```

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  docker-compose │────▶│   Converter     │────▶│   LLM Client    │
│     .yml        │     │  (templates)    │     │   (Ollama)      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                              │                         │
                              ▼                         ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │  HelmChart      │────▶│   Output        │
                        │  (structured)   │     │   (directory)   │
                        └─────────────────┘     └─────────────────┘
```

## Example

Input `docker-compose.yml`:
```yaml
services:
  web:
    image: nginx:latest
    ports:
      - "8080:80"
  api:
    image: node:18
    environment:
      - DATABASE_URL=postgres://db:5432/myapp
```

Output:
```
helm-chart/
├── Chart.yaml
├── values.yaml
└── templates/
    ├── deployment.yaml
    ├── service.yaml
    └── _helpers.tpl
```

Generated `Chart.yaml`:
```yaml
apiVersion: v2
name: myapp
version: 0.1.0
appVersion: "1.0.0"
description: A Helm chart for myapp
type: application
```

## Features

- **Automatic Conversion**: Docker Compose → Helm chart
- **AI Enhancement**: Production-ready with best practices
- **Multiple Services**: Handles multi-service applications
- **Template Generation**: Valid Helm templates with Go templating
- **Best Practices**: Resource limits, health checks, security contexts

## Requirements

- Python 3.11+
- Ollama running locally (or OPENAI_API_KEY)
- Helm installed (to use the chart)

## Installation

```bash
git clone https://github.com/AkiraKane/ai-helm-chart-generator.git
cd ai-helm-chart-generator
```

## Docker

```bash
docker build -t ai-helm-chart-generator .
docker run -v $(pwd):/app/input ai-helm-chart-generator
```

## Interview Talking Points

- **Migration Automation**: Helps migrate from Docker Compose to K8s
- **IaC Generation**: Generates infrastructure as code
- **AI Enhancement**: Uses LLMs to add best practices
- **Helm Expertise**: Demonstrates Helm chart knowledge

## License

MIT
