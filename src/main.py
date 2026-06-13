#!/usr/bin/env python3
"""AI Helm Chart Generator — convert Docker Compose to Helm charts using AI."""

import argparse
import sys
import os

from converter import parse_compose, convert_to_helm, HelmChart
from llm import enhance_chart, check_ollama


def main():
    parser = argparse.ArgumentParser(
        description="Convert Docker Compose to Helm charts using AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s docker-compose.yml                    # Convert to Helm chart
  %(prog)s docker-compose.yml --name myapp       # Specify chart name
  %(prog)s docker-compose.yml --output ./chart   # Output directory
  %(prog)s docker-compose.yml --template         # Template only (no AI)
        """,
    )
    parser.add_argument("file", help="Path to docker-compose.yml")
    parser.add_argument("--name", default="myapp",
                        help="Helm chart name")
    parser.add_argument("--output", "-o", default="./helm-chart",
                        help="Output directory")
    parser.add_argument("--ollama-url", default="http://localhost:11434",
                        help="Ollama API URL")
    parser.add_argument("--model", default="llama3.2",
                        help="Ollama model to use")
    parser.add_argument("--template", action="store_true",
                        help="Generate template only (no AI)")

    args = parser.parse_args()

    # Read compose file
    if not os.path.exists(args.file):
        print(f"Error: File not found: {args.file}", file=sys.stderr)
        sys.exit(1)

    with open(args.file) as f:
        content = f.read()

    # Parse compose
    services = parse_compose(content)
    if not services:
        print("Error: No services found in compose file.", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(services)} services:")
    for svc in services:
        print(f"  - {svc.name}: {svc.image}")
    print()

    # Template mode
    if args.template:
        chart = convert_to_helm(services, args.name)
        _write_chart(chart, args.output)
        return

    # Check Ollama
    if not check_ollama(args.ollama_url):
        if not os.environ.get("OPENAI_API_KEY"):
            print("Error: Neither Ollama nor OPENAI_API_KEY available.",
                  file=sys.stderr)
            print("Use --template for template-based generation.", file=sys.stderr)
            sys.exit(1)

    # Generate with AI
    print("Generating Helm chart with AI...")
    prompt = f"Services:\n"
    for svc in services:
        prompt += f"- {svc.name}: {svc.image}\n"
        if svc.ports:
            prompt += f"  Ports: {', '.join(svc.ports)}\n"
        if svc.environment:
            prompt += f"  Environment: {svc.environment}\n"

    try:
        ai_output = enhance_chart(prompt, args.ollama_url, args.model)
    except ConnectionError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Save AI output
    os.makedirs(args.output, exist_ok=True)
    with open(os.path.join(args.output, "AI_GENERATED.md"), "w") as f:
        f.write(ai_output)
    print(f"\n✅ AI-generated chart saved to {args.output}/AI_GENERATED.md")

    # Also generate template-based chart
    chart = convert_to_helm(services, args.name)
    _write_chart(chart, args.output)


def _write_chart(chart: HelmChart, output_dir: str):
    """Write Helm chart to directory."""
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(os.path.join(output_dir, "templates"), exist_ok=True)

    # Chart.yaml
    with open(os.path.join(output_dir, "Chart.yaml"), "w") as f:
        f.write(chart.generate_chart_yaml())

    # values.yaml
    with open(os.path.join(output_dir, "values.yaml"), "w") as f:
        f.write(chart.generate_values_yaml())

    # Templates
    for name, content in chart.templates.items():
        with open(os.path.join(output_dir, "templates", name), "w") as f:
            f.write(content)

    print(f"✅ Helm chart generated in {output_dir}/")
    print(f"   Chart.yaml")
    print(f"   values.yaml")
    print(f"   templates/")
    for name in chart.templates:
        print(f"     {name}")


if __name__ == "__main__":
    main()
