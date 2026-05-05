import aioboto3
import os
from dotenv import load_dotenv
from decimal import Decimal
import json

load_dotenv()

AWS_REGION       = os.getenv("AWS_REGION")
WORK_ITEMS_TABLE = os.getenv("DYNAMO_WORK_ITEMS_TABLE")
SIGNALS_TABLE    = os.getenv("DYNAMO_SIGNALS_TABLE")

session = aioboto3.Session()

def float_to_decimal(obj):
    """DynamoDB does not accept floats — convert to Decimal."""
    return json.loads(json.dumps(obj), parse_float=Decimal)

async def create_work_item(work_item_id: str, component_id: str, start_time: str):
    async with session.resource("dynamodb", region_name=AWS_REGION) as db:
        table = await db.Table(WORK_ITEMS_TABLE)
        await table.put_item(Item={
            "work_item_id": work_item_id,
            "component_id": component_id,
            "status":       "OPEN",
            "start_time":   start_time,
        })

async def store_signal(signal_id: str, component_id: str, work_item_id: str, payload: dict):
    async with session.resource("dynamodb", region_name=AWS_REGION) as db:
        table = await db.Table(SIGNALS_TABLE)
        await table.put_item(Item={
            "signal_id":    signal_id,
            "component_id": component_id,
            "work_item_id": work_item_id,
            "payload":      float_to_decimal(payload),
        })

async def get_work_item(work_item_id: str) -> dict:
    async with session.resource("dynamodb", region_name=AWS_REGION) as db:
        table = await db.Table(WORK_ITEMS_TABLE)
        response = await table.get_item(Key={"work_item_id": work_item_id})
        return response.get("Item", {})

async def get_all_work_items() -> list:
    async with session.resource("dynamodb", region_name=AWS_REGION) as db:
        table = await db.Table(WORK_ITEMS_TABLE)
        response = await table.scan()
        return response.get("Items", [])

async def get_signals_for_work_item(work_item_id: str) -> list:
    async with session.resource("dynamodb", region_name=AWS_REGION) as db:
        table = await db.Table(SIGNALS_TABLE)
        response = await table.scan(
            FilterExpression="work_item_id = :w",
            ExpressionAttributeValues={":w": work_item_id},
        )
        return response.get("Items", [])

async def update_work_item_status(work_item_id: str, status: str):
    async with session.resource("dynamodb", region_name=AWS_REGION) as db:
        table = await db.Table(WORK_ITEMS_TABLE)
        await table.update_item(
            Key={"work_item_id": work_item_id},
            UpdateExpression="SET #s = :s",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":s": status},
        )

async def save_rca(work_item_id: str, rca: dict, mttr_minutes: float):
    async with session.resource("dynamodb", region_name=AWS_REGION) as db:
        table = await db.Table(WORK_ITEMS_TABLE)
        await table.update_item(
            Key={"work_item_id": work_item_id},
            UpdateExpression="SET rca = :r, mttr_minutes = :m, #s = :s",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":r": rca,
                ":m": Decimal(str(round(mttr_minutes, 2))),
                ":s": "CLOSED",
            },
        )