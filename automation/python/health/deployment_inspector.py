import argparse
import json
import sys

from kubernetes import client, config
from kubernetes.client.exceptions import ApiException


def evaluate_deployment(deployment):
    """Extract Deployment information and determine whether it is healthy"""
    

    desired = deployment.spec.replicas or 0
    ready = deployment.status.ready_replicas or 0
    namespace = deployment.metadata.namespace
    name = deployment.metadata.name
    healthy = ready == desired
    
    results = {"namespace": namespace, "name": name, "desired": desired, "ready": ready, "healthy": healthy}
    
    return results
    

def inspect_deployments():

    config.load_kube_config(context="docker-desktop")
    api = client.AppsV1Api()
    deployment = api.list_deployment_for_all_namespaces(
        _request_timeout=15
    )

    results = []
    
    for i in deployment.items:

        item = evaluate_deployment(i)

        results.append(item)
        
    return results

def run():

    try:
        return main()

    except ApiException as error:
        print(f"Kubernetes API error: {error}", file=sys.stderr)
        return 2

    except Exception as error: # noqa: BLE001
        print(f"Unexpected error: {error}", file=sys.stderr)
        return 2


# Displays the health in a text readable report
def display_text(results):
    """Print a readable report."""

    print("\nKubernetes Deployment Health Report")
    print("-" * 60)

    for deployment in results:
        status = (
            "HEALTHY" if deployment["healthy"]
            else "UNHEALTHY"
        )

        print(
            f'{deployment["namespace"]}/{deployment["name"]}: '
            f'{deployment["ready"]}/{deployment["desired"]}: '
            f'ready - {status}'
        )

    unhealthy = sum(
        not deployment["healthy"]
        for deployment in results
    )


    print("-" * 60)
    print(f"Unhealthy Deployments: {unhealthy}")

# if deployment_inspector.py is called, you can choose between a json format or a text readable report via arguments
def main():
    parser = argparse.ArgumentParser(
        description="Inspect Kubernetes Deployment health."
    )

    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text)"
    )

    args = parser.parse_args()
    results = inspect_deployments()

    if args.format == "json":
        print(json.dumps(results, indent=2))
    else:
        display_text(results)

    return 1 if any(not item["healthy"] for item in results) else 0

if __name__ == "__main__":
    sys.exit(run())