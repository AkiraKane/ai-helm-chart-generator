"""Convert Docker Compose to Helm chart structures."""

import re
from dataclasses import dataclass, field


@dataclass
class HelmValue:
    """A Helm values.yaml entry."""
    key: str
    value: any
    description: str = ""

    def to_yaml(self, indent: int = 0) -> str:
        """Convert to YAML string."""
        prefix = "  " * indent
        if isinstance(self.value, dict):
            lines = [f"{prefix}{self.key}:"]
            for k, v in self.value.items():
                lines.append(f"{prefix}  {k}: {v}")
            return "\n".join(lines)
        elif isinstance(self.value, list):
            lines = [f"{prefix}{self.key}:"]
            for item in self.value:
                lines.append(f"{prefix}  - {item}")
            return "\n".join(lines)
        else:
            return f"{prefix}{self.key}: {self.value}"


@dataclass
class HelmChart:
    """A Helm chart structure."""
    name: str
    version: str = "0.1.0"
    app_version: str = "1.0.0"
    description: str = ""
    values: dict = field(default_factory=dict)
    templates: dict[str, str] = field(default_factory=dict)

    def generate_chart_yaml(self) -> str:
        """Generate Chart.yaml content."""
        return f"""apiVersion: v2
name: {self.name}
version: {self.version}
appVersion: {self.app_version}
description: {self.description or f"A Helm chart for {self.name}"}
type: application"""

    def generate_values_yaml(self) -> str:
        """Generate values.yaml content."""
        lines = []
        for key, value in self.values.items():
            if isinstance(value, dict):
                lines.append(f"{key}:")
                for k, v in value.items():
                    lines.append(f"  {k}: {v}")
            else:
                lines.append(f"{key}: {value}")
        return "\n".join(lines)


@dataclass
class ComposeService:
    """Parsed Docker Compose service."""
    name: str
    image: str = ""
    ports: list[str] = field(default_factory=list)
    environment: dict[str, str] = field(default_factory=dict)
    volumes: list[str] = field(default_factory=list)
    command: str = ""
    depends_on: list[str] = field(default_factory=list)
    replicas: int = 1


def parse_compose(content: str) -> list[ComposeService]:
    """Parse docker-compose.yml content."""
    try:
        import yaml
        data = yaml.safe_load(content)
    except ImportError:
        data = _simple_parse(content)

    if not data or not isinstance(data, dict):
        return []

    services = []
    for name, config in data.get("services", {}).items():
        if not isinstance(config, dict):
            continue

        service = ComposeService(name=name)
        service.image = config.get("image", "")
        service.ports = [str(p) for p in config.get("ports", [])]
        service.command = str(config.get("command", ""))

        # Parse environment
        env = config.get("environment", {})
        if isinstance(env, dict):
            service.environment = {str(k): str(v) for k, v in env.items()}
        elif isinstance(env, list):
            for item in env:
                item_str = str(item)
                if "=" in item_str:
                    key, value = item_str.split("=", 1)
                    service.environment[key] = value

        # Parse volumes
        service.volumes = [str(v) for v in config.get("volumes", [])]

        # Parse depends_on
        deps = config.get("depends_on", [])
        if isinstance(deps, dict):
            service.depends_on = list(deps.keys())
        elif isinstance(deps, list):
            service.depends_on = [str(d) for d in deps]

        services.append(service)

    return services


def convert_to_helm(
    services: list[ComposeService],
    chart_name: str = "myapp",
) -> HelmChart:
    """Convert Docker Compose services to Helm chart."""
    chart = HelmChart(
        name=chart_name,
        description=f"Helm chart for {chart_name}",
    )

    # Generate values
    values = {
        "replicaCount": 1,
        "imagePullSecrets": [],
    }

    # Process each service
    for service in services:
        service_values = {
            "image": service.image,
            "replicaCount": service.replicas,
        }

        if service.ports:
            service_values["ports"] = service.ports

        if service.environment:
            service_values["env"] = service.environment

        if service.volumes:
            service_values["volumes"] = service.volumes

        values[service.name] = service_values

    chart.values = values

    # Generate templates
    chart.templates["deployment.yaml"] = _generate_deployment_template(services)
    chart.templates["service.yaml"] = _generate_service_template(services)
    chart.templates["_helpers.tpl"] = _generate_helpers_template(chart_name)

    return chart


def _generate_deployment_template(services: list[ComposeService]) -> str:
    """Generate deployment.yaml template."""
    templates = []

    for service in services:
        template = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{{{ include "{service.name}.fullname" . }}}}
  labels:
    {{{{- include "{service.name}.labels" . | nindent 4 }}}}
spec:
  replicas: {{{{ .Values.{service.name}.replicaCount | default 1 }}}}
  selector:
    matchLabels:
      {{{{- include "{service.name}.selectorLabels" . | nindent 6 }}}}
  template:
    metadata:
      labels:
        {{{{- include "{service.name}.selectorLabels" . | nindent 8 }}}}
    spec:
      containers:
        - name: {service.name}
          image: "{{{{ .Values.{service.name}.image }}}}"
          imagePullPolicy: IfNotPresent"""

        if service.ports:
            template += f"""
          ports:
            - containerPort: {service.ports[0].split(':')[0] if ':' in service.ports[0] else service.ports[0]}"""

        if service.environment:
            template += f"""
          env: []"""
            template += f"""
            # Environment variables from values.yaml"""

        template += "\n---\n"
        templates.append(template)

    return "\n".join(templates)


def _generate_service_template(services: list[ComposeService]) -> str:
    """Generate service.yaml template."""
    templates = []

    for service in services:
        port = service.ports[0] if service.ports else "80"
        port_num = port.split(':')[0] if ':' in port else port

        template = f"""apiVersion: v1
kind: Service
metadata:
  name: {{{{ include "{service.name}.fullname" . }}}}
  labels:
    {{{{- include "{service.name}.labels" . | nindent 4 }}}}
spec:
  type: ClusterIP
  ports:
    - port: 80
      targetPort: {port_num}
      protocol: TCP
      name: http
  selector:
    {{{{- include "{service.name}.selectorLabels" . | nindent 4 }}}}
---"""
        templates.append(template)

    return "\n".join(templates)


def _generate_helpers_template(chart_name: str) -> str:
    """Generate _helpers.tpl template."""
    return f"""{{{{/*
Expand the name of the chart.
*/}}}}
{{{{- define "{chart_name}.name" -}}}}
{{{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}}}
{{{{- end }}}}

{{{{/*
Create a default fully qualified app name.
*/}}}}
{{{{- define "{chart_name}.fullname" -}}}}
{{{{- if .Values.fullnameOverride }}}}
{{{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}}}
{{{{- else }}}}
{{{{- $name := default .Chart.Name .Values.nameOverride }}}}
{{{{- if contains $name .Release.Name }}}}
{{{{- .Release.Name | trunc 63 | trimSuffix "-" }}}}
{{{{- else }}}}
{{{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}}}
{{{{- end }}}}
{{{{- end }}}}
{{{{- end }}}}

{{{{/*
Common labels
*/}}}}
{{{{- define "{chart_name}.labels" -}}}}
helm.sh/chart: {{{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}}}
{{{{ include "{chart_name}.selectorLabels" . }}}}
{{{{- if .Chart.AppVersion }}}}
app.kubernetes.io/version: {{{{ .Chart.AppVersion | quote }}}}
{{{{- end }}}}
app.kubernetes.io/managed-by: {{{{ .Release.Service }}}}
{{{{- end }}}}

{{{{/*
Selector labels
*/}}}}
{{{{- define "{chart_name}.selectorLabels" -}}}}
app.kubernetes.io/name: {{{{ include "{chart_name}.name" . }}}}
app.kubernetes.io/instance: {{{{ .Release.Name }}}}
{{{{- end }}}}"""


def _simple_parse(content: str) -> dict:
    """Simple YAML parser fallback."""
    result = {"services": {}}
    current_service = None

    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(line) - len(line.lstrip())

        if indent == 0 and ":" in stripped:
            key = stripped.split(":")[0].strip()
            if key == "services":
                continue

        if indent == 2 and ":" in stripped:
            current_service = stripped.split(":")[0].strip()
            result["services"][current_service] = {}
            continue

        if current_service and indent >= 4 and ":" in stripped:
            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip()
            if value:
                result["services"][current_service][key] = value

    return result
