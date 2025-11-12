#!/usr/bin/env python3
"""
Kubernetes MCP Server for OpenShift Full Admin Control
Run this with: python k8s_mcp_server.py
"""

import asyncio
import subprocess
import json
from typing import Any
from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio


# Create MCP server instance
server = Server("kubernetes-admin")


def run_oc_command(args: list) -> dict:
    """Execute oc command and return result"""
    try:
        cmd = ["oc", "--insecure-skip-tls-verify"] + args
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            return {"success": True, "output": result.stdout}
        else:
            return {"success": False, "error": result.stderr}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Command timeout"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List available Kubernetes admin tools"""
    return [
        types.Tool(
            name="k8s_get_resources",
            description="Get Kubernetes resources (pods, nodes, deployments, services, namespaces, etc.)",
            inputSchema={
                "type": "object",
                "properties": {
                    "resource_type": {
                        "type": "string",
                        "description": "Resource type: pods, nodes, deployments, services, namespaces, etc."
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace (optional, omit for cluster-wide resources)"
                    },
                    "name": {
                        "type": "string",
                        "description": "Specific resource name (optional)"
                    },
                    "output": {
                        "type": "string",
                        "description": "Output format: json, yaml, wide (default: json)",
                        "default": "json"
                    }
                },
                "required": ["resource_type"]
            }
        ),
        types.Tool(
            name="k8s_create_namespace",
            description="Create a new namespace/project",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Namespace name"
                    }
                },
                "required": ["name"]
            }
        ),
        types.Tool(
            name="k8s_delete_namespace",
            description="Delete a namespace (WARNING: Deletes all resources)",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Namespace name"
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "Must be true to confirm"
                    }
                },
                "required": ["name", "confirm"]
            }
        ),
        types.Tool(
            name="k8s_create_deployment",
            description="Create a new deployment",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Deployment name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "image": {
                        "type": "string",
                        "description": "Container image (e.g., nginx:latest)"
                    },
                    "replicas": {
                        "type": "integer",
                        "description": "Number of replicas",
                        "default": 1
                    },
                    "port": {
                        "type": "integer",
                        "description": "Container port (optional)"
                    }
                },
                "required": ["name", "namespace", "image"]
            }
        ),
        types.Tool(
            name="k8s_delete_deployment",
            description="Delete a deployment",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Deployment name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    }
                },
                "required": ["name", "namespace"]
            }
        ),
        types.Tool(
            name="k8s_scale_deployment",
            description="Scale a deployment",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Deployment name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "replicas": {
                        "type": "integer",
                        "description": "Number of replicas"
                    }
                },
                "required": ["name", "namespace", "replicas"]
            }
        ),
        types.Tool(
            name="k8s_delete_pod",
            description="Delete a pod",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Pod name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "force": {
                        "type": "boolean",
                        "description": "Force delete (grace period 0)",
                        "default": False
                    }
                },
                "required": ["name", "namespace"]
            }
        ),
        types.Tool(
            name="k8s_restart_deployment",
            description="Restart a deployment (rollout restart)",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Deployment name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    }
                },
                "required": ["name", "namespace"]
            }
        ),
        types.Tool(
            name="k8s_get_logs",
            description="Get pod logs",
            inputSchema={
                "type": "object",
                "properties": {
                    "pod": {
                        "type": "string",
                        "description": "Pod name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "tail": {
                        "type": "integer",
                        "description": "Number of lines from end",
                        "default": 100
                    },
                    "container": {
                        "type": "string",
                        "description": "Container name (optional)"
                    }
                },
                "required": ["pod", "namespace"]
            }
        ),
        types.Tool(
            name="k8s_exec_command",
            description="Execute command in a pod",
            inputSchema={
                "type": "object",
                "properties": {
                    "pod": {
                        "type": "string",
                        "description": "Pod name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "command": {
                        "type": "string",
                        "description": "Command to execute (e.g., 'ls -la', 'df -h')"
                    },
                    "container": {
                        "type": "string",
                        "description": "Container name (optional)"
                    }
                },
                "required": ["pod", "namespace", "command"]
            }
        ),
        types.Tool(
            name="k8s_apply_yaml",
            description="Apply YAML configuration from content",
            inputSchema={
                "type": "object",
                "properties": {
                    "yaml_content": {
                        "type": "string",
                        "description": "YAML configuration content"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Target namespace (optional)"
                    }
                },
                "required": ["yaml_content"]
            }
        ),
        types.Tool(
            name="k8s_expose_service",
            description="Expose a deployment as a service",
            inputSchema={
                "type": "object",
                "properties": {
                    "deployment": {
                        "type": "string",
                        "description": "Deployment name"
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Namespace"
                    },
                    "port": {
                        "type": "integer",
                        "description": "Service port"
                    },
                    "target_port": {
                        "type": "integer",
                        "description": "Target port (optional, defaults to port)"
                    },
                    "type": {
                        "type": "string",
                        "description": "Service type: ClusterIP, NodePort, LoadBalancer",
                        "default": "ClusterIP"
                    }
                },
                "required": ["deployment", "namespace", "port"]
            }
        ),
    ]


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """Handle tool execution"""
    
    if not arguments:
        arguments = {}
    
    try:
        if name == "k8s_get_resources":
            return await get_resources(arguments)
        elif name == "k8s_create_namespace":
            return await create_namespace(arguments)
        elif name == "k8s_delete_namespace":
            return await delete_namespace(arguments)
        elif name == "k8s_create_deployment":
            return await create_deployment(arguments)
        elif name == "k8s_delete_deployment":
            return await delete_deployment(arguments)
        elif name == "k8s_scale_deployment":
            return await scale_deployment(arguments)
        elif name == "k8s_delete_pod":
            return await delete_pod(arguments)
        elif name == "k8s_restart_deployment":
            return await restart_deployment(arguments)
        elif name == "k8s_get_logs":
            return await get_logs(arguments)
        elif name == "k8s_exec_command":
            return await exec_command(arguments)
        elif name == "k8s_apply_yaml":
            return await apply_yaml(arguments)
        elif name == "k8s_expose_service":
            return await expose_service(arguments)
        else:
            return [types.TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ Error: {str(e)}")]


# Tool implementations
async def get_resources(args: dict) -> list[types.TextContent]:
    resource_type = args["resource_type"]
    namespace = args.get("namespace")
    name = args.get("name")
    output = args.get("output", "json")
    
    cmd = ["get", resource_type, "-o", output]
    if namespace:
        cmd.extend(["-n", namespace])
    if name:
        cmd.append(name)
    
    result = run_oc_command(cmd)
    
    if result["success"]:
        text = f"📊 **{resource_type.upper()}**\n\n```{output}\n{result['output']}\n```"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def create_namespace(args: dict) -> list[types.TextContent]:
    name = args["name"]
    result = run_oc_command(["create", "namespace", name])
    
    if result["success"]:
        text = f"✅ Namespace '{name}' created successfully"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def delete_namespace(args: dict) -> list[types.TextContent]:
    name = args["name"]
    confirm = args.get("confirm", False)
    
    if not confirm:
        return [types.TextContent(
            type="text",
            text="❌ Must set confirm=true to delete namespace"
        )]
    
    result = run_oc_command(["delete", "namespace", name])
    
    if result["success"]:
        text = f"✅ Namespace '{name}' deletion initiated"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def create_deployment(args: dict) -> list[types.TextContent]:
    name = args["name"]
    namespace = args["namespace"]
    image = args["image"]
    replicas = args.get("replicas", 1)
    port = args.get("port")
    
    cmd = ["create", "deployment", name, f"--image={image}", "-n", namespace]
    if replicas != 1:
        cmd.append(f"--replicas={replicas}")
    if port:
        cmd.append(f"--port={port}")
    
    result = run_oc_command(cmd)
    
    if result["success"]:
        text = f"✅ Deployment '{name}' created in namespace '{namespace}'"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def delete_deployment(args: dict) -> list[types.TextContent]:
    name = args["name"]
    namespace = args["namespace"]
    
    result = run_oc_command(["delete", "deployment", name, "-n", namespace])
    
    if result["success"]:
        text = f"✅ Deployment '{name}' deleted from namespace '{namespace}'"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def scale_deployment(args: dict) -> list[types.TextContent]:
    name = args["name"]
    namespace = args["namespace"]
    replicas = args["replicas"]
    
    result = run_oc_command([
        "scale", "deployment", name,
        "-n", namespace,
        f"--replicas={replicas}"
    ])
    
    if result["success"]:
        text = f"✅ Deployment '{name}' scaled to {replicas} replicas"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def delete_pod(args: dict) -> list[types.TextContent]:
    name = args["name"]
    namespace = args["namespace"]
    force = args.get("force", False)
    
    cmd = ["delete", "pod", name, "-n", namespace]
    if force:
        cmd.extend(["--grace-period=0", "--force"])
    
    result = run_oc_command(cmd)
    
    if result["success"]:
        text = f"✅ Pod '{name}' deleted from namespace '{namespace}'"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def restart_deployment(args: dict) -> list[types.TextContent]:
    name = args["name"]
    namespace = args["namespace"]
    
    result = run_oc_command([
        "rollout", "restart", "deployment", name, "-n", namespace
    ])
    
    if result["success"]:
        text = f"✅ Deployment '{name}' restart initiated"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def get_logs(args: dict) -> list[types.TextContent]:
    pod = args["pod"]
    namespace = args["namespace"]
    tail = args.get("tail", 100)
    container = args.get("container")
    
    cmd = ["logs", pod, "-n", namespace, f"--tail={tail}"]
    if container:
        cmd.extend(["-c", container])
    
    result = run_oc_command(cmd)
    
    if result["success"]:
        text = f"📝 **Logs from pod '{pod}':**\n\n```\n{result['output']}\n```"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def exec_command(args: dict) -> list[types.TextContent]:
    pod = args["pod"]
    namespace = args["namespace"]
    command = args["command"]
    container = args.get("container")
    
    cmd = ["exec", pod, "-n", namespace]
    if container:
        cmd.extend(["-c", container])
    cmd.append("--")
    cmd.extend(command.split())
    
    result = run_oc_command(cmd)
    
    if result["success"]:
        text = f"💻 **Command output:**\n\n```\n{result['output']}\n```"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def apply_yaml(args: dict) -> list[types.TextContent]:
    yaml_content = args["yaml_content"]
    namespace = args.get("namespace")
    
    import tempfile
    import os
    
    # Write to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(yaml_content)
        temp_file = f.name
    
    cmd = ["apply", "-f", temp_file]
    if namespace:
        cmd.extend(["-n", namespace])
    
    result = run_oc_command(cmd)
    os.unlink(temp_file)
    
    if result["success"]:
        text = f"✅ YAML configuration applied:\n{result['output']}"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def expose_service(args: dict) -> list[types.TextContent]:
    deployment = args["deployment"]
    namespace = args["namespace"]
    port = args["port"]
    target_port = args.get("target_port", port)
    svc_type = args.get("type", "ClusterIP")
    
    result = run_oc_command([
        "expose", "deployment", deployment,
        "-n", namespace,
        f"--port={port}",
        f"--target-port={target_port}",
        f"--type={svc_type}"
    ])
    
    if result["success"]:
        text = f"✅ Service exposed for deployment '{deployment}'"
    else:
        text = f"❌ Error: {result['error']}"
    
    return [types.TextContent(type="text", text=text)]


async def main():
    """Main entry point for the MCP server"""
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="kubernetes-admin",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
