#!/usr/bin/env python3
"""Cosmos DB CRUD using Microsoft Entra authentication."""

import argparse
import json
import os
import sys

from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError
from azure.identity import DefaultAzureCredential


DEFAULT_ENDPOINT = "https://cosmos-db-12345.documents.azure.com:443/"
DEFAULT_DATABASE = "nora-copy-db"
DEFAULT_CONTAINER = "items"


def parse_json(value):
    try:
        data = json.loads(value)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise argparse.ArgumentTypeError("JSON must be an object")
    return data


def build_parser():
    parser = argparse.ArgumentParser(description="Cosmos DB CRUD with DefaultAzureCredential")
    parser.add_argument("--endpoint", default=os.getenv("COSMOS_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--database", default=os.getenv("COSMOS_DATABASE", DEFAULT_DATABASE))
    parser.add_argument("--container", default=os.getenv("COSMOS_CONTAINER", DEFAULT_CONTAINER))
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("containers", help="list containers")
    commands.add_parser("list", help="list items")

    create = commands.add_parser("create", help="create an item")
    create.add_argument("id")
    create.add_argument("partition_key")
    create.add_argument("data", type=parse_json)

    read = commands.add_parser("read", help="read an item")
    read.add_argument("id")
    read.add_argument("partition_key")

    update = commands.add_parser("update", help="update an item")
    update.add_argument("id")
    update.add_argument("partition_key")
    update.add_argument("data", type=parse_json)

    delete = commands.add_parser("delete", help="delete an item")
    delete.add_argument("id")
    delete.add_argument("partition_key")
    return parser


def print_json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main():
    args = build_parser().parse_args()

    try:
        credential = DefaultAzureCredential()
        client = CosmosClient(args.endpoint, credential=credential)
        database = client.get_database_client(args.database)

        if args.command == "containers":
            print_json([item["id"] for item in database.list_containers()])
            return 0

        container = database.get_container_client(args.container)

        if args.command == "list":
            print_json(list(container.read_all_items()))
        elif args.command == "read":
            print_json(container.read_item(args.id, partition_key=args.partition_key))
        elif args.command == "create":
            item = {**args.data, "id": args.id, "partition_key": args.partition_key}
            print_json(container.create_item(item))
        elif args.command == "update":
            item = container.read_item(args.id, partition_key=args.partition_key)
            changes = {key: value for key, value in args.data.items()
                       if key not in {"id", "partition_key"}}
            item.update(changes)
            print_json(container.replace_item(args.id, item))
        elif args.command == "delete":
            container.delete_item(args.id, partition_key=args.partition_key)
            print(f"Deleted {args.id}")
        return 0

    except CosmosResourceNotFoundError:
        print("Item not found, or the partition key is incorrect.", file=sys.stderr)
    except CosmosHttpResponseError as exc:
        if exc.status_code == 403:
            print("Access denied. Reader can only list and read; writes require the "
                  "Cosmos DB Built-in Data Contributor role.", file=sys.stderr)
        else:
            print(f"Cosmos DB error: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
