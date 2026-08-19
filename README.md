# Cosmos DB CRUD example

A small Python command-line tool for learning how to create, read, update, and delete items in Azure Cosmos DB. The included HTML page gives a visual overview of accounts, databases, containers, items, and partition keys.

## Requirements

- Python 3.9 or newer
- An Azure Cosmos DB for NoSQL account
- The account endpoint and access key

## Setup

Open Command Prompt in this folder and create a virtual environment:

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Set the connection values for the current Command Prompt session:

```cmd
set "COSMOS_ENDPOINT=https://cosmos-db-12345.documents.azure.com:443/"
set "COSMOS_KEY=YOUR_COSMOS_KEY"
set "COSMOS_DATABASE=nora-copy-db"
```

Do not store the real key in `.env.example`, the Python file, or Git.

## Find a container

List the containers in `nora-copy-db`:

```cmd
python cosmos_crud.py containers
```

## Microsoft Entra authentication

`cosmos_aad_crud.py` uses `DefaultAzureCredential`, so it does not need an
account key. Sign in with Azure CLI before running it locally:

```cmd
az login
python cosmos_aad_crud.py containers
python cosmos_aad_crud.py --container YOUR_CONTAINER list
```

If your account has the **Cosmos DB Built-in Data Reader** role, you can list
and read data. Create, update, and delete commands require the **Cosmos DB
Built-in Data Contributor** role.

Use the returned container name in the commands below. You can set it once:

```cmd
set "COSMOS_CONTAINER=YOUR_CONTAINER"
```

## CRUD commands

Create an item:

```cmd
python cosmos_crud.py create 1 customer-42 "{\"name\":\"Uday\"}"
```

Read it:

```cmd
python cosmos_crud.py read 1 customer-42
```

Update it:

```cmd
python cosmos_crud.py update 1 customer-42 "{\"name\":\"Updated\"}"
```

List all items:

```cmd
python cosmos_crud.py list
```

Delete the item:

```cmd
python cosmos_crud.py delete 1 customer-42
```

The first value is the item `id`. The second is its `partition_key`; both are needed for read, update, and delete operations.

## Create a database and container

Only use this if the database or container does not exist:

```cmd
python cosmos_crud.py --database nora-copy-db --container items init
```

The new container uses `/partition_key` as its partition-key path.

## Visual guide

Open `cosmos_db_guide.html` in a browser, or run:

```cmd
start cosmos_db_guide.html
```
