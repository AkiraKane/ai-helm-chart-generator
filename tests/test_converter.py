"""Tests for Docker Compose to Helm converter."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
from converter import parse_compose, convert_to_helm, ComposeService, HelmChart


class TestComposeService:
    def test_defaults(self):
        svc = ComposeService(name="test")
        assert svc.image == ""
        assert svc.replicas == 1


class TestParseCompose:
    def test_empty(self):
        services = parse_compose("")
        assert services == []

    def test_simple_service(self):
        content = """
services:
  web:
    image: nginx:latest
    ports:
      - "8080:80"
"""
        services = parse_compose(content)
        assert len(services) == 1
        assert services[0].name == "web"
        assert services[0].image == "nginx:latest"
        assert len(services[0].ports) == 1

    def test_multiple_services(self):
        content = """
services:
  web:
    image: nginx
  api:
    image: node:18
"""
        services = parse_compose(content)
        assert len(services) == 2

    def test_with_environment(self):
        content = """
services:
  app:
    image: node
    environment:
      NODE_ENV: production
"""
        services = parse_compose(content)
        assert services[0].environment["NODE_ENV"] == "production"


class TestHelmChart:
    def test_chart_yaml(self):
        chart = HelmChart(name="testapp")
        yaml_content = chart.generate_chart_yaml()
        assert "name: testapp" in yaml_content
        assert "version: 0.1.0" in yaml_content

    def test_values_yaml(self):
        chart = HelmChart(name="testapp")
        chart.values = {"replicaCount": 3, "image": "nginx"}
        yaml_content = chart.generate_values_yaml()
        assert "replicaCount: 3" in yaml_content
        assert "image: nginx" in yaml_content


class TestConvertToHelm:
    def test_single_service(self):
        services = [ComposeService(name="web", image="nginx:latest")]
        chart = convert_to_helm(services, "testapp")
        assert chart.name == "testapp"
        assert "web" in chart.values
        assert "deployment.yaml" in chart.templates
        assert "service.yaml" in chart.templates

    def test_with_ports(self):
        services = [ComposeService(name="web", image="nginx", ports=["8080:80"])]
        chart = convert_to_helm(services)
        assert "ports" in chart.values["web"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
