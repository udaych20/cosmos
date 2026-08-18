#!/usr/bin/env python3
"""Small command-line tool for working with Cosmos DB items."""

import argparse
import json
import os
import sys

try:
    from azure.cosmos import CosmosClient, PartitionKey
    from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError
except ImportError:
    print("Missing dependency. Run: python -m pip install azure-cosmos", file=sys.stderr)
    raise SystemExit(1)


DEFAULT_ENDPOINT = "https://cosmos-db-12345.documents.azure.com:443/"
DEFAULT_DATABASE = "nora-copy-db"
DEFAULT_CONTAINER = "items"


def parse_json(value):
    try:
        result = json.loads(value)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"invalid JSON: {exc}") from exc
    if not isinstance(result, dict):
        raise argparse.ArgumentTypeError("JSON value must be an object")
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Azure Cosmos DB CRUD utility")
    parser.add_argument("--endpoint", default=os.getenv("COSMOS_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--database", default=os.getenv("COSMOS_DATABASE", DEFAULT_DATABASE))
    parser.add_argument("--container", default=os.getenv("COSMOS_CONTAINER", DEFAULT_CONTAINER))

    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="create the database and container if absent")
    commands.add_parser("containers", help="list containers in the database")

    create = commands.add_parser("create", help="create an item")
    create.add_argument("id")
    create.add_argument("partition_key")
    create.add_argument("data", type=parse_json, help="additional fields as a JSON object")

    read = commands.add_parser("read", help="read an item")
    read.add_argument("id")
    read.add_argument("partition_key")

    update = commands.add_parser("update", help="merge fields into an existing item")
    update.add_argument("id")
    update.add_argument("partition_key")
    update.add_argument("data", type=parse_json, help="fields to merge as a JSON object")

    delete = commands.add_parser("delete", help="delete an item")
    delete.add_argument("id")
    delete.add_argument("partition_key")

    commands.add_parser("list", help="list all items across partitions")
    return parser


def connect(args):
    key = os.getenv("COSMOS_KEY")
    if not key:
        raise RuntimeError("COSMOS_KEY is not set")

    return CosmosClient(args.endpoint, credential=key)


def print_json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main():
    args = build_parser().parse_args()

    try:
        client = connect(args)

        if args.command == "init":
            database = client.create_database_if_not_exists(id=args.database)
            database.create_container_if_not_exists(
                id=args.container,
                partition_key=PartitionKey(path="/partition_key"),
            )
            print(f"Ready: database={args.database}, container={args.container}")
            return 0

        database = client.get_database_client(args.database)

        if args.command == "containers":
            print_json([entry["id"] for entry in database.list_containers()])
            return 0

        container = database.get_container_client(args.container)

        if args.command == "create":
            item = dict(args.data)
            item.update({"id": args.id, "partition_key": args.partition_key})
            print_json(container.create_item(body=item))

        elif args.command == "read":
            print_json(container.read_item(item=args.id, partition_key=args.partition_key))

        elif args.command == "update":
            item = container.read_item(item=args.id, partition_key=args.partition_key)
            changes = dict(args.data)
            changes.pop("id", None)
            changes.pop("partition_key", None)
            item.update(changes)
            print_json(container.replace_item(item=args.id, body=item))

        elif args.command == "delete":
            container.delete_item(item=args.id, partition_key=args.partition_key)
            print(f"Deleted item {args.id!r} from partition {args.partition_key!r}")

        elif args.command == "list":
            print_json(list(container.read_all_items()))

        return 0

    except CosmosResourceNotFoundError:
        print("Item not found, or the partition key is incorrect.", file=sys.stderr)
    except (CosmosHttpResponseError, RuntimeError) as exc:
        print(f"Cosmos DB error: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
