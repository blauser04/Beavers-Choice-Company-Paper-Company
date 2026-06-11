import pandas as pd
import numpy as np
import os
import time
from dotenv import load_dotenv
import ast
from sqlalchemy.sql import text
from datetime import datetime, timedelta
from typing import Dict, List, Union
from sqlalchemy import create_engine, Engine


load_dotenv()
# Create an SQLite database
db_engine = create_engine("sqlite:///munder_difflin.db")

# List containing the different kinds of papers 
paper_supplies = [
    # Paper Types (priced per sheet unless specified)
    {"item_name": "A4 paper",                         "category": "paper",        "unit_price": 0.05},
    {"item_name": "Letter-sized paper",              "category": "paper",        "unit_price": 0.06},
    {"item_name": "Cardstock",                        "category": "paper",        "unit_price": 0.15},
    {"item_name": "Colored paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Glossy paper",                     "category": "paper",        "unit_price": 0.20},
    {"item_name": "Matte paper",                      "category": "paper",        "unit_price": 0.18},
    {"item_name": "Recycled paper",                   "category": "paper",        "unit_price": 0.08},
    {"item_name": "Eco-friendly paper",               "category": "paper",        "unit_price": 0.12},
    {"item_name": "Poster paper",                     "category": "paper",        "unit_price": 0.25},
    {"item_name": "Banner paper",                     "category": "paper",        "unit_price": 0.30},
    {"item_name": "Kraft paper",                      "category": "paper",        "unit_price": 0.10},
    {"item_name": "Construction paper",               "category": "paper",        "unit_price": 0.07},
    {"item_name": "Wrapping paper",                   "category": "paper",        "unit_price": 0.15},
    {"item_name": "Glitter paper",                    "category": "paper",        "unit_price": 0.22},
    {"item_name": "Decorative paper",                 "category": "paper",        "unit_price": 0.18},
    {"item_name": "Letterhead paper",                 "category": "paper",        "unit_price": 0.12},
    {"item_name": "Legal-size paper",                 "category": "paper",        "unit_price": 0.08},
    {"item_name": "Crepe paper",                      "category": "paper",        "unit_price": 0.05},
    {"item_name": "Photo paper",                      "category": "paper",        "unit_price": 0.25},
    {"item_name": "Uncoated paper",                   "category": "paper",        "unit_price": 0.06},
    {"item_name": "Butcher paper",                    "category": "paper",        "unit_price": 0.10},
    {"item_name": "Heavyweight paper",                "category": "paper",        "unit_price": 0.20},
    {"item_name": "Standard copy paper",              "category": "paper",        "unit_price": 0.04},
    {"item_name": "Bright-colored paper",             "category": "paper",        "unit_price": 0.12},
    {"item_name": "Patterned paper",                  "category": "paper",        "unit_price": 0.15},

    # Product Types (priced per unit)
    {"item_name": "Paper plates",                     "category": "product",      "unit_price": 0.10},  # per plate
    {"item_name": "Paper cups",                       "category": "product",      "unit_price": 0.08},  # per cup
    {"item_name": "Paper napkins",                    "category": "product",      "unit_price": 0.02},  # per napkin
    {"item_name": "Disposable cups",                  "category": "product",      "unit_price": 0.10},  # per cup
    {"item_name": "Table covers",                     "category": "product",      "unit_price": 1.50},  # per cover
    {"item_name": "Envelopes",                        "category": "product",      "unit_price": 0.05},  # per envelope
    {"item_name": "Sticky notes",                     "category": "product",      "unit_price": 0.03},  # per sheet
    {"item_name": "Notepads",                         "category": "product",      "unit_price": 2.00},  # per pad
    {"item_name": "Invitation cards",                 "category": "product",      "unit_price": 0.50},  # per card
    {"item_name": "Flyers",                           "category": "product",      "unit_price": 0.15},  # per flyer
    {"item_name": "Party streamers",                  "category": "product",      "unit_price": 0.05},  # per roll
    {"item_name": "Decorative adhesive tape (washi tape)", "category": "product", "unit_price": 0.20},  # per roll
    {"item_name": "Paper party bags",                 "category": "product",      "unit_price": 0.25},  # per bag
    {"item_name": "Name tags with lanyards",          "category": "product",      "unit_price": 0.75},  # per tag
    {"item_name": "Presentation folders",             "category": "product",      "unit_price": 0.50},  # per folder

    # Large-format items (priced per unit)
    {"item_name": "Large poster paper (24x36 inches)", "category": "large_format", "unit_price": 1.00},
    {"item_name": "Rolls of banner paper (36-inch width)", "category": "large_format", "unit_price": 2.50},

    # Specialty papers
    {"item_name": "100 lb cover stock",               "category": "specialty",    "unit_price": 0.50},
    {"item_name": "80 lb text paper",                 "category": "specialty",    "unit_price": 0.40},
    {"item_name": "250 gsm cardstock",                "category": "specialty",    "unit_price": 0.30},
    {"item_name": "220 gsm poster paper",             "category": "specialty",    "unit_price": 0.35},
]

# Given below are some utility functions you can use to implement your multi-agent system

def generate_sample_inventory(paper_supplies: list, coverage: float = 0.4, seed: int = 137) -> pd.DataFrame:
    """
    Generate inventory for exactly a specified percentage of items from the full paper supply list.

    This function randomly selects exactly `coverage` × N items from the `paper_supplies` list,
    and assigns each selected item:
    - a random stock quantity between 200 and 800,
    - a minimum stock level between 50 and 150.

    The random seed ensures reproducibility of selection and stock levels.

    Args:
        paper_supplies (list): A list of dictionaries, each representing a paper item with
                               keys 'item_name', 'category', and 'unit_price'.
        coverage (float, optional): Fraction of items to include in the inventory (default is 0.4, or 40%).
        seed (int, optional): Random seed for reproducibility (default is 137).

    Returns:
        pd.DataFrame: A DataFrame with the selected items and assigned inventory values, including:
                      - item_name
                      - category
                      - unit_price
                      - current_stock
                      - min_stock_level
    """
    # Ensure reproducible random output
    np.random.seed(seed)

    # Calculate number of items to include based on coverage
    num_items = int(len(paper_supplies) * coverage)

    # Randomly select item indices without replacement
    selected_indices = np.random.choice(
        range(len(paper_supplies)),
        size=num_items,
        replace=False
    )

    # Extract selected items from paper_supplies list
    selected_items = [paper_supplies[i] for i in selected_indices]

    # Construct inventory records
    inventory = []
    for item in selected_items:
        inventory.append({
            "item_name": item["item_name"],
            "category": item["category"],
            "unit_price": item["unit_price"],
            "current_stock": np.random.randint(200, 800),  # Realistic stock range
            "min_stock_level": np.random.randint(50, 150)  # Reasonable threshold for reordering
        })

    # Return inventory as a pandas DataFrame
    return pd.DataFrame(inventory)

def init_database(db_engine: Engine, seed: int = 137) -> Engine:    
    """
    Set up the Munder Difflin database with all required tables and initial records.

    This function performs the following tasks:
    - Creates the 'transactions' table for logging stock orders and sales
    - Loads customer inquiries from 'quote_requests.csv' into a 'quote_requests' table
    - Loads previous quotes from 'quotes.csv' into a 'quotes' table, extracting useful metadata
    - Generates a random subset of paper inventory using `generate_sample_inventory`
    - Inserts initial financial records including available cash and starting stock levels

    Args:
        db_engine (Engine): A SQLAlchemy engine connected to the SQLite database.
        seed (int, optional): A random seed used to control reproducibility of inventory stock levels.
                              Default is 137.

    Returns:
        Engine: The same SQLAlchemy engine, after initializing all necessary tables and records.

    Raises:
        Exception: If an error occurs during setup, the exception is printed and raised.
    """
    try:
        # ----------------------------
        # 1. Create an empty 'transactions' table schema
        # ----------------------------
        transactions_schema = pd.DataFrame({
            "id": [],
            "item_name": [],
            "transaction_type": [],  # 'stock_orders' or 'sales'
            "units": [],             # Quantity involved
            "price": [],             # Total price for the transaction
            "transaction_date": [],  # ISO-formatted date
        })
        transactions_schema.to_sql("transactions", db_engine, if_exists="replace", index=False)

        # Set a consistent starting date
        initial_date = datetime(2025, 1, 1).isoformat()

        # ----------------------------
        # 2. Load and initialize 'quote_requests' table
        # ----------------------------
        quote_requests_df = pd.read_csv("quote_requests.csv")
        quote_requests_df["id"] = range(1, len(quote_requests_df) + 1)
        quote_requests_df.to_sql("quote_requests", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 3. Load and transform 'quotes' table
        # ----------------------------
        quotes_df = pd.read_csv("quotes.csv")
        quotes_df["request_id"] = range(1, len(quotes_df) + 1)
        quotes_df["order_date"] = initial_date

        # Unpack metadata fields (job_type, order_size, event_type) if present
        if "request_metadata" in quotes_df.columns:
            quotes_df["request_metadata"] = quotes_df["request_metadata"].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) else x
            )
            quotes_df["job_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("job_type", ""))
            quotes_df["order_size"] = quotes_df["request_metadata"].apply(lambda x: x.get("order_size", ""))
            quotes_df["event_type"] = quotes_df["request_metadata"].apply(lambda x: x.get("event_type", ""))

        # Retain only relevant columns
        quotes_df = quotes_df[[
            "request_id",
            "total_amount",
            "quote_explanation",
            "order_date",
            "job_type",
            "order_size",
            "event_type"
        ]]
        quotes_df.to_sql("quotes", db_engine, if_exists="replace", index=False)

        # ----------------------------
        # 4. Generate inventory and seed stock
        # ----------------------------
        inventory_df = generate_sample_inventory(paper_supplies, seed=seed)

        # Seed initial transactions
        initial_transactions = []

        # Add a starting cash balance via a dummy sales transaction
        initial_transactions.append({
            "item_name": None,
            "transaction_type": "sales",
            "units": None,
            "price": 50000.0,
            "transaction_date": initial_date,
        })

        # Add one stock order transaction per inventory item
        for _, item in inventory_df.iterrows():
            initial_transactions.append({
                "item_name": item["item_name"],
                "transaction_type": "stock_orders",
                "units": item["current_stock"],
                "price": item["current_stock"] * item["unit_price"],
                "transaction_date": initial_date,
            })

        # Commit transactions to database
        pd.DataFrame(initial_transactions).to_sql("transactions", db_engine, if_exists="append", index=False)

        # Save the inventory reference table
        inventory_df.to_sql("inventory", db_engine, if_exists="replace", index=False)

        return db_engine

    except Exception as e:
        print(f"Error initializing database: {e}")
        raise

def create_transaction(
    item_name: str,
    transaction_type: str,
    quantity: int,
    price: float,
    date: Union[str, datetime],
) -> int:
    """
    This function records a transaction of type 'stock_orders' or 'sales' with a specified
    item name, quantity, total price, and transaction date into the 'transactions' table of the database.

    Args:
        item_name (str): The name of the item involved in the transaction.
        transaction_type (str): Either 'stock_orders' or 'sales'.
        quantity (int): Number of units involved in the transaction.
        price (float): Total price of the transaction.
        date (str or datetime): Date of the transaction in ISO 8601 format.

    Returns:
        int: The ID of the newly inserted transaction.

    Raises:
        ValueError: If `transaction_type` is not 'stock_orders' or 'sales'.
        Exception: For other database or execution errors.
    """
    try:
        # Convert datetime to ISO string if necessary
        date_str = date.isoformat() if isinstance(date, datetime) else date

        # Validate transaction type
        if transaction_type not in {"stock_orders", "sales"}:
            raise ValueError("Transaction type must be 'stock_orders' or 'sales'")

        # Prepare transaction record as a single-row DataFrame
        transaction = pd.DataFrame([{
            "item_name": item_name,
            "transaction_type": transaction_type,
            "units": quantity,
            "price": price,
            "transaction_date": date_str,
        }])

        # Insert the record into the database
        transaction.to_sql("transactions", db_engine, if_exists="append", index=False)

        # Fetch and return the ID of the inserted row
        result = pd.read_sql("SELECT last_insert_rowid() as id", db_engine)
        return int(result.iloc[0]["id"])

    except Exception as e:
        print(f"Error creating transaction: {e}")
        raise

def get_all_inventory(as_of_date: str) -> Dict[str, int]:
    """
    Retrieve a snapshot of available inventory as of a specific date.

    This function calculates the net quantity of each item by summing 
    all stock orders and subtracting all sales up to and including the given date.

    Only items with positive stock are included in the result.

    Args:
        as_of_date (str): ISO-formatted date string (YYYY-MM-DD) representing the inventory cutoff.

    Returns:
        Dict[str, int]: A dictionary mapping item names to their current stock levels.
    """
    # SQL query to compute stock levels per item as of the given date
    query = """
        SELECT
            item_name,
            SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END) as stock
        FROM transactions
        WHERE item_name IS NOT NULL
        AND transaction_date <= :as_of_date
        GROUP BY item_name
        HAVING stock > 0
    """

    # Execute the query with the date parameter
    result = pd.read_sql(query, db_engine, params={"as_of_date": as_of_date})

    # Convert the result into a dictionary {item_name: stock}
    return dict(zip(result["item_name"], result["stock"]))

def get_stock_level(item_name: str, as_of_date: Union[str, datetime]) -> pd.DataFrame:
    """
    Retrieve the stock level of a specific item as of a given date.

    This function calculates the net stock by summing all 'stock_orders' and 
    subtracting all 'sales' transactions for the specified item up to the given date.

    Args:
        item_name (str): The name of the item to look up.
        as_of_date (str or datetime): The cutoff date (inclusive) for calculating stock.

    Returns:
        pd.DataFrame: A single-row DataFrame with columns 'item_name' and 'current_stock'.
    """
    # Convert date to ISO string format if it's a datetime object
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # SQL query to compute net stock level for the item
    stock_query = """
        SELECT
            item_name,
            COALESCE(SUM(CASE
                WHEN transaction_type = 'stock_orders' THEN units
                WHEN transaction_type = 'sales' THEN -units
                ELSE 0
            END), 0) AS current_stock
        FROM transactions
        WHERE item_name = :item_name
        AND transaction_date <= :as_of_date
    """

    # Execute query and return result as a DataFrame
    return pd.read_sql(
        stock_query,
        db_engine,
        params={"item_name": item_name, "as_of_date": as_of_date},
    )

def get_supplier_delivery_date(input_date_str: str, quantity: int) -> str:
    """
    Estimate the supplier delivery date based on the requested order quantity and a starting date.

    Delivery lead time increases with order size:
        - ≤10 units: same day
        - 11–100 units: 1 day
        - 101–1000 units: 4 days
        - >1000 units: 7 days

    Args:
        input_date_str (str): The starting date in ISO format (YYYY-MM-DD).
        quantity (int): The number of units in the order.

    Returns:
        str: Estimated delivery date in ISO format (YYYY-MM-DD).
    """
    # Debug log (comment out in production if needed)
    print(f"FUNC (get_supplier_delivery_date): Calculating for qty {quantity} from date string '{input_date_str}'")

    # Attempt to parse the input date
    try:
        input_date_dt = datetime.fromisoformat(input_date_str.split("T")[0])
    except (ValueError, TypeError):
        # Fallback to current date on format error
        print(f"WARN (get_supplier_delivery_date): Invalid date format '{input_date_str}', using today as base.")
        input_date_dt = datetime.now()

    # Determine delivery delay based on quantity
    if quantity <= 10:
        days = 0
    elif quantity <= 100:
        days = 1
    elif quantity <= 1000:
        days = 4
    else:
        days = 7

    # Add delivery days to the starting date
    delivery_date_dt = input_date_dt + timedelta(days=days)

    # Return formatted delivery date
    return delivery_date_dt.strftime("%Y-%m-%d")

def get_cash_balance(as_of_date: Union[str, datetime]) -> float:
    """
    Calculate the current cash balance as of a specified date.

    The balance is computed by subtracting total stock purchase costs ('stock_orders')
    from total revenue ('sales') recorded in the transactions table up to the given date.

    Args:
        as_of_date (str or datetime): The cutoff date (inclusive) in ISO format or as a datetime object.

    Returns:
        float: Net cash balance as of the given date. Returns 0.0 if no transactions exist or an error occurs.
    """
    try:
        # Convert date to ISO format if it's a datetime object
        if isinstance(as_of_date, datetime):
            as_of_date = as_of_date.isoformat()

        # Query all transactions on or before the specified date
        transactions = pd.read_sql(
            "SELECT * FROM transactions WHERE transaction_date <= :as_of_date",
            db_engine,
            params={"as_of_date": as_of_date},
        )

        # Compute the difference between sales and stock purchases
        if not transactions.empty:
            total_sales = transactions.loc[transactions["transaction_type"] == "sales", "price"].sum()
            total_purchases = transactions.loc[transactions["transaction_type"] == "stock_orders", "price"].sum()
            return float(total_sales - total_purchases)

        return 0.0

    except Exception as e:
        print(f"Error getting cash balance: {e}")
        return 0.0


def generate_financial_report(as_of_date: Union[str, datetime]) -> Dict:
    """
    Generate a complete financial report for the company as of a specific date.

    This includes:
    - Cash balance
    - Inventory valuation
    - Combined asset total
    - Itemized inventory breakdown
    - Top 5 best-selling products

    Args:
        as_of_date (str or datetime): The date (inclusive) for which to generate the report.

    Returns:
        Dict: A dictionary containing the financial report fields:
            - 'as_of_date': The date of the report
            - 'cash_balance': Total cash available
            - 'inventory_value': Total value of inventory
            - 'total_assets': Combined cash and inventory value
            - 'inventory_summary': List of items with stock and valuation details
            - 'top_selling_products': List of top 5 products by revenue
    """
    # Normalize date input
    if isinstance(as_of_date, datetime):
        as_of_date = as_of_date.isoformat()

    # Get current cash balance
    cash = get_cash_balance(as_of_date)

    # Get current inventory snapshot
    inventory_df = pd.read_sql("SELECT * FROM inventory", db_engine)
    inventory_value = 0.0
    inventory_summary = []

    # Compute total inventory value and summary by item
    for _, item in inventory_df.iterrows():
        stock_info = get_stock_level(item["item_name"], as_of_date)
        stock = stock_info["current_stock"].iloc[0]
        item_value = stock * item["unit_price"]
        inventory_value += item_value

        inventory_summary.append({
            "item_name": item["item_name"],
            "stock": stock,
            "unit_price": item["unit_price"],
            "value": item_value,
        })

    # Identify top-selling products by revenue
    top_sales_query = """
        SELECT item_name, SUM(units) as total_units, SUM(price) as total_revenue
        FROM transactions
        WHERE transaction_type = 'sales' AND transaction_date <= :date
        GROUP BY item_name
        ORDER BY total_revenue DESC
        LIMIT 5
    """
    top_sales = pd.read_sql(top_sales_query, db_engine, params={"date": as_of_date})
    top_selling_products = top_sales.to_dict(orient="records")

    return {
        "as_of_date": as_of_date,
        "cash_balance": cash,
        "inventory_value": inventory_value,
        "total_assets": cash + inventory_value,
        "inventory_summary": inventory_summary,
        "top_selling_products": top_selling_products,
    }


def search_quote_history(search_terms: List[str], limit: int = 20) -> List[Dict]:
    """
    Retrieve a list of historical quotes that match any of the provided search terms.

    The function searches both the original customer request (from `quote_requests`) and
    the explanation for the quote (from `quotes`) for each keyword. Results are sorted by
    most recent order date and limited by the `limit` parameter.

    Args:
        search_terms (List[str]): List of terms to match against customer requests and explanations.
        limit (int, optional): Maximum number of quote records to return. Default is 5.

    Returns:
        List[Dict]: A list of matching quotes, each represented as a dictionary with fields:
            - total_amount
            - job_type
            - order_size
            - event_type
            - order_date
    """
    conditions = []
    params = {}

    # Build SQL WHERE clause using LIKE filters for each search term
    for i, term in enumerate(search_terms):
        param_name = f"term_{i}"
        conditions.append(
            f"(LOWER(qr.response) LIKE :{param_name} OR "
            f"LOWER(q.quote_explanation) LIKE :{param_name})"
        )
        params[param_name] = f"%{term.lower()}%"

    # Combine conditions; fallback to always-true if no terms provided
    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # NOTE: we intentionally do NOT return qr.response (the original request text) OR
    # q.quote_explanation. The JOIN/WHERE still match on both for keyword search, but
    # surfacing their text leaked OTHER orders' item names/quantities (e.g. an explanation
    # mentioning "A4 glossy paper and A3 matte paper"), which the quoting agent copied into
    # the current quote — causing cross-request contamination and mis-mappings. History is
    # for PRICING context only (amounts/sizes), never for deciding what to quote.
    query = f"""
        SELECT
            q.total_amount,
            q.job_type,
            q.order_size,
            q.event_type,
            q.order_date
        FROM quotes q
        JOIN quote_requests qr ON q.request_id = qr.id
        WHERE {where_clause}
        ORDER BY q.order_date DESC
        LIMIT {limit}
    """

    # Execute parameterized query
    with db_engine.connect() as conn:
        result = conn.execute(text(query), params)
        return [dict(row._mapping) for row in result]

########################
########################
########################
# YOUR MULTI AGENT STARTS HERE
########################
########################
########################

# Set up and load your env parameters and instantiate your model.
import json
import re
from smolagents import ToolCallingAgent, CodeAgent, OpenAIServerModel, tool

# Load env and instantiate model (Vocareum-hosted OpenAI proxy).
#dotenv.load_dotenv()
_api_key = os.getenv("UDACITY_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
model = OpenAIServerModel(
    model_id="gpt-4o-mini",
    api_base=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
    api_key=_api_key,
)

# Catalog lookup so tools can validate item names and look up unit prices.
ITEM_PRICE_LOOKUP: Dict[str, float] = {item["item_name"]: item["unit_price"] for item in paper_supplies}
ITEM_CATEGORY_LOOKUP: Dict[str, str] = {item["item_name"]: item["category"] for item in paper_supplies}
ALL_ITEM_NAMES: List[str] = [item["item_name"] for item in paper_supplies]

#calculate bulk discount rate
def _bulk_discount_rate(quantity: int) -> float:
    """Bulk discount tiers — applied per-line-item based on the line's quantity."""
    if quantity >= 1000:
        return 0.15
    if quantity >= 500:
        return 0.10
    if quantity >= 100:
        return 0.05
    return 0.0


# Customer packaging units -> number of catalog base units (sheets / individual items).
# Pricing is always done in base units, so non-standard units must be converted first.
UNIT_CONVERSIONS = {
    "ream": 500, "reams": 500,
    "case": 5000, "cases": 5000, "carton": 5000, "cartons": 5000,  # 10 reams
    "box": 10, "boxes": 10,                 # 1 box = 10 units (cups, plates, etc.)
    "pack": 100, "packs": 100, "packet": 100, "packets": 100,
    "bundle": 100, "bundles": 100,
}
# Units that already equal one catalog base unit (no conversion needed).
_BASE_UNITS = {"", "sheet", "sheets", "unit", "units", "each", "piece", "pieces"}


def normalize_units(item_name: str, quantity: int, unit: str) -> int:
    """Convert customer units (reams, boxes) to catalog base units (sheets / individual
    items). Unknown or blank units are returned unchanged (treated as base units)."""
    factor = UNIT_CONVERSIONS.get(str(unit).strip().lower(), 1)
    return int(quantity) * factor


# -------------------- Tools for Inventory Agent --------------------

@tool
def check_item_stock(item_name: str, as_of_date: str) -> str:
    """
    Check the current stock for a single inventory item as of a given date.

    Args:
        item_name: Exact item name from the catalog (e.g., "A4 paper").
        as_of_date: ISO date string (YYYY-MM-DD).

    Returns:
        JSON string with item_name, current_stock, and whether it exists in the catalog.
    """
    if item_name not in ITEM_PRICE_LOOKUP:
        return json.dumps({"item_name": item_name, "in_catalog": False, "current_stock": 0})
    df = get_stock_level(item_name, as_of_date)
    stock = int(df["current_stock"].iloc[0]) if not df.empty else 0
    return json.dumps({"item_name": item_name, "in_catalog": True, "current_stock": stock})


@tool
def get_inventory_snapshot(as_of_date: str) -> str:
    """
    Get all items currently in positive stock as of the given date.

    Args:
        as_of_date: ISO date string (YYYY-MM-DD).

    Returns:
        JSON object mapping item_name → current_stock.
    """
    return json.dumps(get_all_inventory(as_of_date))


@tool
def restock_item(item_name: str, quantity: int, as_of_date: str) -> str:
    """
    Place a stock order to replenish inventory. Records a 'stock_orders' transaction
    (which reduces cash and increases stock) and returns the supplier delivery estimate.

    Args:
        item_name: Exact item name from the catalog.
        quantity: Number of units to order (must be > 0).
        as_of_date: ISO date string (YYYY-MM-DD) for when the order is placed.

    Returns:
        JSON with transaction_id, cost, and estimated_delivery_date — or an error.
    """
    if item_name not in ITEM_PRICE_LOOKUP:
        return json.dumps({"error": f"Unknown item: {item_name!r}"})
    if quantity <= 0:
        return json.dumps({"error": "Quantity must be positive."})
    unit_price = ITEM_PRICE_LOOKUP[item_name]
    cost = round(unit_price * quantity, 2)
    tx_id = create_transaction(item_name, "stock_orders", quantity, cost, as_of_date)
    eta = get_supplier_delivery_date(as_of_date, quantity)
    return json.dumps({
        "transaction_id": tx_id,
        "item_name": item_name,
        "quantity": quantity,
        "cost": cost,
        "estimated_delivery_date": eta,
    })


# -------------------- Tools for Quoting Agent --------------------

@tool
def get_paper_catalog() -> str:
    """
    Return the full catalog of paper items with categories and unit prices.
    Quoting agents should use this to map customer requests to EXACT item names.

    Returns:
        JSON list of {item_name, category, unit_price}.
    """
    return json.dumps(paper_supplies)


@tool
def lookup_quote_history(search_terms: List[str]) -> str:
    """
    Find historical quotes whose original request or explanation matches the given terms.
    Returns PRICING context only (amounts/sizes) — never item lists — so it cannot leak
    other orders' items into the current quote.

    Args:
        search_terms: Keywords to match (e.g., ["wedding", "cardstock"]).

    Returns:
        JSON list of past quotes (up to 5), each with total_amount, job_type, order_size,
        event_type, order_date.
    """
    history = search_quote_history(search_terms, limit=5)
    return json.dumps(history, default=str)


@tool
def calculate_quote_total(items_json: str) -> str:
    """
    Compute a priced quote with per-line bulk discounts applied.

    Discount tiers (per line item, based on the CONVERTED base-unit quantity):
        ≥1000 units → 15% off,  ≥500 → 10% off,  ≥100 → 5% off,  else no discount.

    Args:
        items_json: JSON string of a list like:
            [{"item_name": "A4 paper", "quantity": 200},
             {"item_name": "A4 paper", "quantity": 500, "unit": "ream"}]
            The optional "unit" field is the customer's packaging unit (e.g. "ream",
            "box", "case"); it is converted to catalog base units (sheets / individual
            items) before pricing. Omit "unit" (or use "sheet"/"unit") when quantity is
            already in base units.

    Returns:
        JSON with line_items (each echoing the converted base-unit "quantity" and any
        "unit_warning"), subtotal, total_discount, and total.
    """
    try:
        items = json.loads(items_json)
        assert isinstance(items, list)
    except Exception as e:
        return json.dumps({"error": f"items_json must be a JSON array: {e}"})

    line_items, subtotal, total_discount = [], 0.0, 0.0
    for it in items:
        name = it.get("item_name")
        raw_qty = int(it.get("quantity", 0))
        unit = str(it.get("unit", "")).strip().lower()
        if name not in ITEM_PRICE_LOOKUP:
            line_items.append({"item_name": name, "quantity": raw_qty, "error": "not in catalog"})
            continue
        # Convert any non-standard packaging unit (reams, boxes, ...) to base units
        # BEFORE pricing, so we never undercharge by pricing reams at the sheet rate.
        qty = normalize_units(name, raw_qty, unit)
        unit_price = ITEM_PRICE_LOOKUP[name]
        gross = unit_price * qty
        rate = _bulk_discount_rate(qty)
        discount = gross * rate
        net = gross - discount
        line = {
            "item_name": name,
            "quantity": qty,
            "unit_price": unit_price,
            "gross": round(gross, 2),
            "discount_rate": rate,
            "discount": round(discount, 2),
            "net": round(net, 2),
        }
        # Surface unrecognized non-base units so the orchestrator can confirm with the
        # customer instead of silently pricing at the base-unit rate.
        if unit and unit not in UNIT_CONVERSIONS and unit not in _BASE_UNITS:
            line["unit_warning"] = f"unrecognized unit {unit!r}; confirm quantity with customer"
        line_items.append(line)
        subtotal += gross
        total_discount += discount

    return json.dumps({
        "line_items": line_items,
        "subtotal": round(subtotal, 2),
        "total_discount": round(total_discount, 2),
        "total": round(subtotal - total_discount, 2),
    })


# -------------------- Tools for Ordering Agent --------------------

@tool
def check_cash_balance_tool(as_of_date: str) -> str:
    """
    Return the company's current cash balance as of the given date.

    Args:
        as_of_date: ISO date string (YYYY-MM-DD).

    Returns:
        JSON {"cash_balance": float}.
    """
    return json.dumps({"cash_balance": round(get_cash_balance(as_of_date), 2)})


@tool
def check_supplier_eta(as_of_date: str, quantity: int) -> str:
    """
    Estimate when a supplier order of `quantity` units placed on `as_of_date` would arrive.

    Args:
        as_of_date: ISO date string (YYYY-MM-DD).
        quantity: Number of units in the prospective order.

    Returns:
        JSON {"order_date": ..., "estimated_delivery_date": ...}.
    """
    eta = get_supplier_delivery_date(as_of_date, quantity)
    return json.dumps({"order_date": as_of_date, "estimated_delivery_date": eta})


@tool
def financial_health_check(as_of_date: str) -> str:
    """
    Generate a compact financial snapshot (cash, inventory valuation, total assets,
    and the top selling products) as of the given date. Used by the ordering agent
    to sanity-check that the company can afford a proposed restock + sale before
    finalizing a transaction.

    Args:
        as_of_date: ISO date string (YYYY-MM-DD).

    Returns:
        JSON with cash_balance, inventory_value, total_assets, and top_selling_products
        (truncated to top 3 for response size).
    """
    report = generate_financial_report(as_of_date)
    return json.dumps({
        "as_of_date": report["as_of_date"],
        "cash_balance": round(report["cash_balance"], 2),
        "inventory_value": round(report["inventory_value"], 2),
        "total_assets": round(report["total_assets"], 2),
        "top_selling_products": report["top_selling_products"][:3],
    }, default=str)


@tool
def record_sale(sales_json: str, as_of_date: str) -> str:
    """
    Record one or more sales transactions. Each line item must have item_name, quantity, and total_price.

    A sale is REFUSED (not recorded) if its quantity exceeds the item's available stock
    as of `as_of_date` — selling more than is in stock would drive inventory negative.
    Restock the item first (which increases available stock) and record the sale again.

    Args:
        sales_json: JSON list like [{"item_name": "A4 paper", "quantity": 200, "total_price": 9.50}, ...].
        as_of_date: ISO date string (YYYY-MM-DD).

    Returns:
        JSON list of recorded transaction_ids (or per-line errors, including
        "insufficient_stock" for refused lines).
    """
    try:
        sales = json.loads(sales_json)
        assert isinstance(sales, list)
    except Exception as e:
        return json.dumps({"error": f"sales_json must be a JSON array: {e}"})

    recorded = []
    for s in sales:
        try:
            name = s["item_name"]
            qty = int(s["quantity"])
            # Guard: never record a sale that exceeds available stock (prevents negative
            # inventory). get_stock_level nets stock_orders minus sales up to as_of_date,
            # so any restock already recorded for this order counts toward availability.
            df = get_stock_level(name, as_of_date)
            available = int(df["current_stock"].iloc[0]) if not df.empty else 0
            if qty > available:
                recorded.append({
                    "item_name": name,
                    "error": "insufficient_stock",
                    "requested": qty,
                    "available": available,
                    "message": f"sale not recorded: requested {qty}, only {available} in stock — restock first",
                })
                continue
            tx_id = create_transaction(
                name, "sales", qty, float(s["total_price"]), as_of_date,
            )
            recorded.append({"item_name": name, "transaction_id": tx_id, "quantity": qty})
        except Exception as e:
            recorded.append({"item_name": s.get("item_name"), "error": str(e)})
    return json.dumps({"recorded": recorded})


# -------------------- Worker Agents --------------------

def _coerce_extra_to_text(value) -> str:
    """Render structured data the orchestrator may pass as JSON text."""
    if isinstance(value, (dict, list)):
        try:
            return json.dumps(value)
        except (TypeError, ValueError):
            return str(value)
    return str(value)

# Tool calling agent
class RobustToolCallingAgent(ToolCallingAgent):
    """ToolCallingAgent whose call interface tolerates the orchestrator passing
    structured data positionally (e.g. quoting_agent("...", item_list)) or via an
    additional_args keyword. A managed agent's normal __call__ accepts only one
    positional task string, so such calls would otherwise raise
    'TypeError: __call__() takes 2 positional arguments but 3 were given'. Here we
    fold any extra positional/keyword data into the single task string as JSON so the
    underlying agent still receives one well-formed natural-language task."""

    def __call__(self, task: str, *extra, additional_args=None, **kwargs):
        parts = [str(task)]
        parts.extend(_coerce_extra_to_text(e) for e in extra)
        if additional_args is not None:
            parts.append(_coerce_extra_to_text(additional_args))
        merged_task = " ".join(parts)
        return super().__call__(merged_task, **kwargs)


# Lower step caps keep API spend in check; these tasks don't need long traces. #Increased to 15 because steps were getting truncated
inventory_agent = RobustToolCallingAgent(
    tools=[check_item_stock, get_inventory_snapshot, restock_item],
    model=model,
    name="inventory_agent",
    description=(
        "Checks paper-stock levels and orders supplier restocks. Call this agent with a "
        "natural-language task like 'check stock of A4 paper as of 2025-04-01 and restock "
        "if below 200 units'."
    ),
    max_steps=15,
)

# Quoting Agent.
# Ensure no data is being leaked into the next quote request
quoting_agent = RobustToolCallingAgent(
    tools=[lookup_quote_history, get_paper_catalog, calculate_quote_total],
    model=model,
    name="quoting_agent",
    description=(
        "Generates customer quotes. Prices EXACTLY the item list given in the task and "
        "nothing else — it must not add, drop, or substitute items, and must never take "
        "items or quantities from quote history (lookup_quote_history is pricing context "
        "only). Maps the requested items to the catalog and applies bulk discounts. Call "
        "with a task like 'quote 200 sheets of A4 paper and 100 sheets of cardstock'."
    ),
    max_steps=15,
)
# Ordering agent
ordering_agent = RobustToolCallingAgent(
    tools=[record_sale, check_supplier_eta, check_cash_balance_tool, financial_health_check],
    model=model,
    name="ordering_agent",
    description=(
        "Finalizes accepted quotes by recording sales transactions. Also reports cash "
        "balance, supplier delivery ETAs, and overall financial health (cash + inventory "
        "+ top sellers) so it can refuse orders the company can't afford. Call with a "
        "JSON list of line items priced by the quoting agent."
    ),
    max_steps=15,
)

# Compact catalog string for inline injection into the orchestrator prompt.
# Skipping a tool round-trip for catalog lookup shaves ~10-15s per request.
_CATALOG_LINES = [
    f"  - {it['item_name']!r:55s} ({it['category']:13s}) ${it['unit_price']:.2f}"
    for it in paper_supplies
]
CATALOG_TEXT = "\n".join(_CATALOG_LINES)

# Orchestrator — CodeAgent so it can dispatch to multiple managed agents in one
# Python block (vs. ToolCallingAgent's one-tool-call-per-step). Roughly halves
# the per-request LLM round-trip count on this workload.
orchestrator = CodeAgent(
    tools=[],
    model=model,
    name="orchestrator",
    description="Top-level orchestrator for Munder Difflin customer requests.",
    managed_agents=[inventory_agent, quoting_agent, ordering_agent],
    max_steps=15,
    additional_authorized_imports=["json"],
)


# -------------------- Customer-facing response validation Post-Processing --------------------

# Patterns that indicate internal implementation leaked into a customer message.
_CODE_TAG_RE = re.compile(r"<\s*code\s*>.*?<\s*/\s*code\s*>", re.DOTALL | re.IGNORECASE)
_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
_AGENT_CALL_RE = re.compile(
    r"\b(?:inventory_agent|quoting_agent|ordering_agent|final_answer|"
    r"check_item_stock|restock_item|calculate_quote_total|lookup_quote_history|"
    r"record_sale|financial_health_check)\s*\(",
)
# Pseudo-code conditionals like "if financial_health.is_healthy:".
_PSEUDOCODE_RE = re.compile(r"^\s*(?:if|for|while|def|return)\b.*:\s*$", re.MULTILINE)
# Phrases / conditional language that expose internal operational uncertainty.
_OPS_PHRASE_RE = re.compile(
    r"keep\s+monitoring|monitor(?:ing)?\s+(?:the\s+|our\s+)?inventory|"
    r"check\s+with\s+(?:our\s+)?supplier|"
    r"depending\s+on\s+(?:our\s+)?cash\s*flow|cash\s*flow|"
    # Financial-position disclosures — the customer must never see these.
    r"cash\s+position|our\s+finances|financial\s+(?:position|situation|health|standing|constraints?)|"
    r"cannot\s+afford|can'?t\s+afford|unable\s+to\s+afford|insufficient\s+funds|lack\s+of\s+funds|"
    r"ability\s+to\s+fulfill|fulfill(?:ing)?\s+future\s+orders|"
    r"inventory\s+(?:levels?|management)|keep\s+an?\s+eye\s+on\s+(?:our\s+)?(?:stock|inventory)|"
    r"replenish(?:ing|ment)?\s+(?:our\s+)?(?:stock|inventory)|"
    # Internal restock/supplier-order logistics — customer sees only the delivery date.
    r"(?:successfully\s+)?ordered\s+\d[\d,]*\s+units|placed\s+an\s+order\s+for\s+\d|"
    r"order(?:ed|ing)?\s+\d[\d,]*\s+units", re.IGNORECASE)

# A trailing "due to / because of ... <financial keyword>" reason clause — strip just
# the reason, keeping the main statement (e.g. "...unable to fulfill the order at this
# time due to our cash position." -> "...unable to fulfill the order at this time.").
_REASON_TAIL_RE = re.compile(
    r"[\s,]*(?:due to|because of|owing to|as a result of|because)\b[^.?!]*?"
    r"(?:cash|financ\w*|funds?|afford|budget|monetary)[^.?!]*",
    re.IGNORECASE)

# Conditional connector + an operational noun in the SAME clause = hedge about capacity.
_OPS_CONDITIONAL_RE = re.compile(
    r"\b(?:if|as long as|so long as|provided|assuming|depending on|subject to|"
    r"once we|pending|since|because)\b", re.IGNORECASE)
_OPS_NOUN_RE = re.compile(
    r"\b(?:stock|inventory|supplies|supplier|restock\w*|cash\s*flow|fulfill\w*|"
    r"capacity|availability)\b", re.IGNORECASE)

_SUBORD_START_RE = re.compile(
    r"^\s*(?:since|because|although|though|while|if|provided|assuming|once|when|"
    r"unless|so long as|as long as|depending on|subject to)\b", re.IGNORECASE)

# Whole-sentence internal disclosures: stock counts, per-item fulfillment status, and
# internal restock-need framing. These have no salvageable customer content, so the
# ENTIRE sentence is dropped (clause-level trimming would leave fragments like
# "Unfortunately."). Examples this kills:
#   "...could not be fulfilled as we only have 188 sheets available."
#   "...we need to restock to cover your requested quantity of 2000 units."
#   "This item has been successfully recorded in your order."
#   "We expect additional stock to arrive by April 11, 2025."
_INTERNAL_STATUS_RE = re.compile(
    r"only\s+have\s+\d|"
    r"we\s+have\s+\d[\d,]*\s+(?:sheets|units|rolls|reams|sets)|"
    r"\d[\d,]*\s+(?:sheets|units|rolls|reams|sets)\s+(?:are\s+|is\s+|were\s+|was\s+)?(?:available|in\s+stock)|"
    r"only\s+\d[\d,]*\s+(?:sheets|units|rolls|reams|sets)\s+(?:were|was|are|is)\s+available|"
    r"need(?:s|ed)?\s+to\s+restock\s+to\s+cover|"
    r"(?:successfully\s+)?recorded\s+in\s+your\s+order|"
    r"could\s+not\s+be\s+fulfilled|additional\s+stock\s+to\s+arrive|"
    r"successfully\s+processed|processed\s+\d[\d,]*\s+(?:sheets|units|rolls|reams|sets)|"
    r"insufficient\s+stock|stock\s+levels?|you\s+will\s+be\s+notified|notified\s+once\s+we|"
    r"in\s+the\s+process\s+of\s+restocking\s+(?:this\s+item|it)\b|"
    r"stock\s+insufficiency|stock\s+issues?|could\s+not\s+be\s+sold|"
    r"stock\s+limitations?|an\s+order\s+for\s+\d|on\s+the\s+way|confirmed\s+for\s+delivery",
    re.IGNORECASE)
# Clause boundaries: punctuation followed by space (so "$1,500" / "April 20, 2025" don't split badly).
_CLAUSE_SPLIT_RE = re.compile(r"(\s*;\s+|\s*:\s+|,\s+|\s+—\s+|\s+-\s+)")

def _is_operational_hedge(clause: str) -> bool:
    if _OPS_PHRASE_RE.search(clause):
        return True
    return bool(_OPS_CONDITIONAL_RE.search(clause) and _OPS_NOUN_RE.search(clause))

# Internal code check for text
def _contains_internal_code(text: str) -> bool:
    """Return True if `text` exposes internal implementation details to the customer."""
    if "<code" in text.lower() or "```" in text:
        return True
    if _AGENT_CALL_RE.search(text):
        return True
    if _PSEUDOCODE_RE.search(text):
        return True
    return False

# Remove internal code from text
def _strip_internal_code(text: str) -> str:
    """Remove leaked <code> blocks, fenced code, inline backticks, bare agent/tool
    invocations, and pseudo-code lines from a response."""
    text = _CODE_TAG_RE.sub("", text)
    text = _FENCE_RE.sub("", text)
    text = text.replace("`", "")
    # Drop any remaining lines that are bare agent/tool calls or pseudo-code.
    kept = [
        ln for ln in text.splitlines()
        if not _AGENT_CALL_RE.search(ln) and not _PSEUDOCODE_RE.match(ln)
    ]
    text = "\n".join(kept)
    # Collapse the blank lines left behind by removed blocks.
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

# Remove hege clauses that create ambiguous text
def _strip_hedge_clauses(sentence: str) -> str:
    """Remove only the offending clause(s) from a sentence, keeping the rest (so a
    delivery date inside a hedged sentence survives). Returns "" if nothing useful
    remains or only a dangling subordinate fragment is left."""
    # First drop any trailing financial "due to ..." reason clause, keeping the rest.
    sentence = _REASON_TAIL_RE.sub("", sentence)
    clauses = _CLAUSE_SPLIT_RE.split(sentence)[0::2]
    keep = [not _is_operational_hedge(c) for c in clauses]
    if all(keep):
        return sentence.strip()  # untouched — preserves bullets, prices, dates
    rebuilt = [c.strip() for i, c in enumerate(clauses) if keep[i] and c.strip()]
    if not rebuilt:
        return ""
    if len(rebuilt) == 1 and _SUBORD_START_RE.match(rebuilt[0]):
        return ""  # avoid dangling "Since we had to restock…" fragments
    result = ", ".join(rebuilt)
    if not re.search(r"[.!?]$", result):
        result += "."
    return result[0].upper() + result[1:]

# Ensure the message projects confidence responses
def _scrub_operational_uncertainty(text: str) -> str:
    """Strip internal operational-uncertainty / hedging clauses so the message projects
    confidence. Plain delivery facts (e.g. "delivered by <date>") and pricing are
    preserved; only hedge clauses are removed."""
    lines = []
    for line in text.splitlines():
        sentences = re.split(r"(?<=[.!?])\s+", line)
        kept = []
        for s in sentences:
            if not s.strip():
                continue
            if _INTERNAL_STATUS_RE.search(s):
                continue  # drop the whole sentence — pure internal stock/status disclosure
            s2 = _strip_hedge_clauses(s)
            if s2:
                kept.append(s2)
        lines.append(" ".join(kept))
    out = "\n".join(lines)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()

# Fail stop to prevent code from showing in the message
def _recompose_customer_response(raw_text: str, request_text: str, as_of_date: str) -> str:
    """
    Last-resort recomposition: ask the model to turn a leaked/internal draft into a
    clean, customer-facing quote. Used only when validation detects code in the
    orchestrator's final answer, so future runs never ship implementation details.
    """
    instruction = (
        "You are a sales assistant for Munder Difflin Paper Company. Below is an "
        "internal working draft produced while handling a customer request dated "
        f"{as_of_date}. Rewrite it as a single clean, professional, customer-facing "
        "quote in plain prose.\n\n"
        "STRICT RULES:\n"
        "- Output ONLY the message the customer should read.\n"
        "- NEVER include code, code fences, <code> tags, backticks, JSON, pseudo-code, "
        "conditionals, variable names, or references to agents/tools/functions.\n"
        "- Preserve the concrete numbers (quantities, unit prices, discounts, "
        "subtotal, total, delivery dates) that appear in the draft.\n"
        "- If the draft is incomplete or never produced a quote, write a brief, polite "
        "acknowledgement that the request is being processed and a representative will "
        "follow up with final pricing.\n\n"
        f"CUSTOMER REQUEST:\n{request_text}\n\n"
        f"INTERNAL DRAFT:\n{raw_text}"
    )
    try:
        result = model.generate(
            [{"role": "user", "content": [{"type": "text", "text": instruction}]}]
        )
        content = result.content if hasattr(result, "content") else str(result)
        cleaned = _strip_internal_code(str(content))
        if cleaned and not _contains_internal_code(cleaned):
            return cleaned
        return cleaned or _strip_internal_code(raw_text)
    except Exception as e:
        print(f"WARN (_recompose_customer_response): recomposition failed: {e}")
        # Fall back to a deterministic strip so we never return raw code.
        return _strip_internal_code(raw_text)


_MD_BOLD_RE = re.compile(r"\*\*(.+?)\*\*|__(.+?)__", re.DOTALL)
_MD_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+", re.MULTILINE)

# Remove markdown
def _strip_markdown(text: str) -> str:
    """Remove Markdown emphasis/heading markup so the customer message reads as plain
    text (e.g. "**A4 paper**" -> "A4 paper", "**Subtotal:**" -> "Subtotal:")."""
    text = _MD_BOLD_RE.sub(lambda m: m.group(1) or m.group(2) or "", text)
    text = text.replace("**", "").replace("__", "")  # clean up any stray markers
    text = _MD_HEADING_RE.sub("", text)
    return text


# Customers never hear about restocking — only the expected delivery date. Convert any
# restock phrasing the model emits into a plain delivery-date note, then remove leftover
# restock words. "your X is in the process of being restocked and your order is expected
# to be delivered by [date]" -> "your X is expected to be delivered by [date]".
_RESTOCK_DELIVERY_RE = re.compile(
    r"(your\s+.+?\s+(?:is|are))\s+in the process of being restocked\s*,?\s+and\s+"
    r"your order\s+is\s+(expected to be delivered)", re.IGNORECASE)
_RESTOCK_DONE_DELIVERY_RE = re.compile(
    r"(your\s+.+?)\s+(?:has been|have been|was|were)\s+re-?stocked\s*,?\s+and\s+"
    r"(?:will be|is|are)?\s*(?:expected to be\s+)?delivered", re.IGNORECASE)
# Any standalone restock mention left over (no delivery clause).
_RESTOCK_WORD_RE = re.compile(
    r"\s*(?:is|are)\s+in the process of being restocked\b|"
    r"\bbeing\s+re-?stocked\b|\bre-?stock(?:ing|ed)?\b", re.IGNORECASE)


def _strip_restock_wording(text: str) -> str:
    """Customers never hear about restocking — only the delivery date. Convert
    restock+delivery phrasing into a plain delivery note and drop leftover restock words."""
    text = _RESTOCK_DELIVERY_RE.sub(r"\1 \2", text)
    text = _RESTOCK_DONE_DELIVERY_RE.sub(r"\1 is expected to be delivered", text)
    text = _RESTOCK_WORD_RE.sub("", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text


# Items named in a delivery note (handles a merged "X and Y" note too).
_DELIVERY_ITEMS_RE = re.compile(
    r"your\s+(.+?)\s+(?:is|are)\s+expected to be delivered", re.IGNORECASE)
_UNAVAIL_HEADER = "Unfortunately, the following item(s) are currently unavailable:"
_UNAVAIL_FOOTER = "Please place your order for these item(s) at a later time."
# A line that opens the unavailable section (tolerant of model wording variants, incl.
# "...the following items were :" / "unable to fulfill the following items:").
_UNAVAIL_HEADER_RE = re.compile(
    r"currently unavailable\b.*:\s*$|the following items?\b.*:\s*$", re.IGNORECASE)
# Bullet text that is internal reasoning / not a real item name -> drop it.
_BAD_BULLET_RE = re.compile(
    r"could not be sold|we are ensuring|order contained|stock issue|due to stock|"
    r"those items|some items|we are|we will|^none$|^n/?a$|"
    r"an order for|on the way|stock limitation|confirmed for delivery", re.IGNORECASE)

# Removing orphaned headers that were causing wierd formatting
def _drop_orphan_unavailable_header(text: str) -> str:
    """Remove an unavailable-section header AND its trailing footer if no bullets remain."""
    lines = text.splitlines()
    out = []
    orphaned = False
    for i, line in enumerate(lines):
        if _UNAVAIL_HEADER_RE.search(line.strip()):
            following = [l for l in lines[i + 1:] if l.strip()]
            if not (following and following[0].lstrip().startswith("-")):
                orphaned = True   # header has no bullets -> drop it (and its footer below)
                continue
            orphaned = False
        # Drop the now-orphaned footer line that belonged to the removed header.
        if orphaned and line.strip() == _UNAVAIL_FOOTER:
            orphaned = False
            continue
        out.append(line)
    return "\n".join(out)

# Item split to fix formatting around item name formatting
def _item_names(captured: str) -> list:
    """Split a captured 'X and Y, Z' item phrase into individual lowercased names."""
    return [p.strip().strip(".").lower() for p in re.split(r",|\band\b", captured) if p.strip()]

# Prevent items with delivery date from showing as unavailable
def _dedupe_delivered_from_unavailable(text: str) -> str:
    """An item with a delivery date must NOT also appear in the 'currently unavailable'
    section. Remove any unavailable bullet naming such an item; drop an orphaned header."""
    delivered = set()
    for m in _DELIVERY_ITEMS_RE.finditer(text):
        delivered.update(_item_names(m.group(1)))
    if not delivered:
        return text
    kept = []
    for line in text.splitlines():
        m = re.match(r"\s*-\s*(.+?)(?::|$)", line)
        if m and m.group(1).strip().lower() in delivered:
            continue
        kept.append(line)
    return _drop_orphan_unavailable_header("\n".join(kept))

# Prevent items with delivery date from showing as unavailable
def _dedupe_quoted_from_unavailable(text: str) -> str:
    """An item that is quoted (a line item included in the totals) must NOT also appear in
    the 'currently unavailable' section. Remove any unavailable bullet naming a quoted
    item; drop an orphaned header."""
    quoted = {_canon_item(m.group(1)) for m in _QUOTE_ITEM_RE.finditer(text)}
    quoted.discard("")
    if not quoted:
        return text
    kept = []
    for line in text.splitlines():
        m = re.match(r"\s*-\s*(.+?)(?::|$)", line)
        if m and _canon_item(m.group(1)) in quoted:  # canonical match (e.g. "of A3 matte paper" == "Matte paper")
            continue
        kept.append(line)
    return _drop_orphan_unavailable_header("\n".join(kept))

# Format items that are unavailable
def _normalize_unavailable_bullets(text: str) -> str:
    """Unavailable bullets must be just the item NAME — strip any ": out of stock (...)"
    suffix and drop bullets that are internal reasoning rather than an item name."""
    out = []
    for line in text.splitlines():
        if _UNAVAIL_HEADER_RE.search(line.strip()):
            out.append(_UNAVAIL_HEADER)  # canonicalize header (strip any negative reason)
            continue
        m = re.match(r"(\s*)-\s*(.+)$", line)
        if m:
            raw = m.group(2).split(":")[0].strip()
            if not raw or _BAD_BULLET_RE.search(raw):
                continue  # drop ambiguous / internal bullet
            name = _clean_item_name(raw) or raw  # strip leading qty/"of"/"%"/unit words
            out.append(f"{m.group(1)}- {name}")
            continue
        out.append(line)
    return _drop_orphan_unavailable_header("\n".join(out))


# A concrete delivery date: a month name + day, or an ISO date.
_CONCRETE_DATE_RE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December)\s+\d{1,2}\b|\b\d{4}-\d{2}-\d{2}\b", re.IGNORECASE)

# Reroute orders without a delivery date to unavailable to prevent ambiguous responses
def _reroute_dateless_delivery(text: str) -> str:
    """A delivery note is only valid with a SPECIFIC date. Remove any delivery note that
    lacks a concrete date (e.g. "expected to be delivered shortly") and move those items
    into the 'currently unavailable' section instead."""
    moved, kept = [], []
    for line in text.splitlines():
        if "expected to be delivered" in line.lower() and not _CONCRETE_DATE_RE.search(line):
            m = _DELIVERY_ITEMS_RE.search(line)
            if m and m.group(1).strip().lower() != "order":  # leave the order-level line alone
                moved.extend(p.strip().strip(".") for p in re.split(r",|\band\b", m.group(1)) if p.strip())
                continue  # drop the vague (dateless) per-item delivery note
        kept.append(line)
    text = "\n".join(kept)
    if not moved:
        return text
    bullets = [f"- {nm}" for nm in moved]
    lines = text.splitlines()
    header_idx = next((i for i, l in enumerate(lines) if _UNAVAIL_HEADER_RE.search(l.strip())), None)
    if header_idx is not None:
        last = max(i for i, l in enumerate(lines) if l.lstrip().startswith("-"))
        lines[last + 1:last + 1] = bullets
        return "\n".join(lines)
    block = "\n".join([_UNAVAIL_HEADER, *bullets, _UNAVAIL_FOOTER])
    m = re.search(r"\n\s*Best Regards,", text)
    if m:
        return text[:m.start()] + "\n\n" + block + text[m.start():]
    return text + "\n\n" + block


# A quoted line item, e.g. "Glossy paper: 500 sheets at $0.20 each".
_QUOTE_ITEM_RE = re.compile(r"^\s*(.+?):\s*[\d,]+\s+\w+\s+at\s+\$", re.MULTILINE)

# Cleaning up ambiguous message responses
def _ensure_delivery_or_notice(text: str) -> str:
    """If the order is being fulfilled (has totals) but no delivery date is present at
    all, tell the customer they will be notified when the item(s) will be delivered."""
    if "Grand Total" not in text or "expected to be delivered" in text.lower():
        return text
    items = [m.group(1).strip() for m in _QUOTE_ITEM_RE.finditer(text)]
    if not items:
        return text
    if len(items) == 1:
        joined = f"your {items[0]}"
    else:
        joined = "your " + ", ".join(items[:-1]) + " and " + items[-1]
    notice = f"Please note that you will be notified in the future when {joined} will be delivered."
    m = re.search(r"\n\s*Best Regards,", text)
    if m:
        return text[:m.start()] + "\n\n" + notice + text[m.start():]
    return text + "\n\n" + notice


# Money in line items / totals (handles thousands separators).
_GROSS_RE = re.compile(r"Gross Amount:\s*\$([\d,]+\.\d{2})", re.IGNORECASE)
_LINE_DISCOUNT_RE = re.compile(r"Discount:\s*[^$\n]*\(\$([\d,]+\.\d{2})\)", re.IGNORECASE)
_NET_RE = re.compile(r"Net Amount:\s*\$([\d,]+\.\d{2})", re.IGNORECASE)


# A whole-order "unable to fulfill" decline (optionally followed by its resubmit line).
_DECLINE_RE = re.compile(
    r"(?:Unfortunately,?\s*)?we (?:are|were) unable to fulfill this order at this time[^.!?]*\.\s*"
    r"(?:Please (?:place your order|resubmit)[^.!?]*\.\s*)?",
    re.IGNORECASE)

# Prevent issue where ambiguous calculations happen when an order can only be partially filled.
def _drop_whole_order_decline_when_quoted(text: str) -> str:
    """The whole-order decline ("we are unable to fulfill this order at this time") is only
    valid when NOTHING is quoted. If the order has a quote (totals present), the order is
    being fulfilled — remove the contradictory decline (and its negative stock wording)."""
    if "Grand Total" not in text:
        return text  # genuine whole-order decline (no quote) — keep it
    return _DECLINE_RE.sub("", text)

# Ensure Subtotal calculates to what is displayed to the customer
def _recompute_totals_from_lines(text: str) -> str:
    """The Subtotal / Total Discount / Grand Total must equal the sum of the DISPLAYED
    line items. The orchestrator sometimes prices items it doesn't quote (unavailable
    items, or a unit it double-converted), inflating the totals. Recompute the totals
    from the shown line items so they always reconcile with what the customer sees."""
    grosses = [float(m.group(1).replace(",", "")) for m in _GROSS_RE.finditer(text)]
    nets = [float(m.group(1).replace(",", "")) for m in _NET_RE.finditer(text)]
    discounts = [float(m.group(1).replace(",", "")) for m in _LINE_DISCOUNT_RE.finditer(text)]
    if not grosses or "Grand Total" not in text:
        return text
    sub, disc, grand = round(sum(grosses), 2), round(sum(discounts), 2), round(sum(nets), 2)
    text = re.sub(r"(Gross Subtotal:\s*)\$[\d,]+\.\d{2}", lambda m: f"{m.group(1)}${sub:,.2f}", text)
    text = re.sub(r"(Discount Applied:\s*)\$[\d,]+\.\d{2}", lambda m: f"{m.group(1)}${disc:,.2f}", text)
    text = re.sub(r"(Net Grand Total:\s*)\$[\d,]+\.\d{2}", lambda m: f"{m.group(1)}${grand:,.2f}", text)
    return text


# A requested "<qty> <bulk-unit?> <measure?> <item phrase>" segment in the request text.
_REQ_QTY_RE = re.compile(
    r"(\d[\d,]*)\s+"
    r"(reams?|cases?|cartons?|boxes?|packs?|packets?|bundles?)?\s*"
    r"(?:sheets?|rolls?|units?|sets?|pieces?|of\s+)?\s*"
    r"([a-zA-Z][a-zA-Z0-9\"'./\- ]*?)"
    r"(?=,|;|\.|\band\b|\n|\s-\s|$|"
    r"\bwe\s+(?:need|would|require)\b|\bplease\b|\bi\s+(?:need|would|require)\b|"
    r"\bfor\s+(?:our|the|my)\b|\bdelivered\b|\bneeded\b|\bto\s+ensure\b|\bby\s+(?:april|may|june))",
    re.IGNORECASE)

# A full quoted line-item block (name line + Gross/Discount/Net), for re-pricing.
_QUOTE_BLOCK_RE = re.compile(
    r"^(?P<name>[^\n:]+?):[ \t]*(?P<qty>[\d,]+)[ \t]+(?P<unit>\w+)[ \t]+at[ \t]+"
    r"\$(?P<price>[\d.]+)[ \t]+each(?P<suffix>[^\n]*)\n"
    r"[ \t]*Gross Amount:[^\n]*\n"
    r"[ \t]*Discount:[^\n]*\n"
    r"[ \t]*Net Amount:[^\n]*",
    re.IGNORECASE | re.MULTILINE)


def _requested_quantities(request_text: str) -> dict:
    """Map canonical item token -> the BASE-UNIT quantity the customer actually requested."""
    out = {}
    for m in _REQ_QTY_RE.finditer(request_text or ""):
        qty = int(m.group(1).replace(",", ""))
        unit = (m.group(2) or "").strip().lower()
        tok = _canon_item(m.group(3))
        if tok and tok not in out:
            out[tok] = normalize_units("", qty, unit)  # convert reams/boxes -> base units
    return out


def _pin_quantities(request_text: str, response_text: str) -> str:
    """Correct any quoted line-item quantity that doesn't match what the customer requested
    (the model sometimes quotes available stock instead of the requested amount). The line
    is re-priced from the catalog unit price + bulk-discount tier; _recompute_totals_from_lines
    (run afterward) re-derives the totals. Only corrects when the line canonically matches a
    requested item, so it never invents a quantity."""
    requested = _requested_quantities(request_text)
    if not requested:
        return response_text
    # Count canon tokens across quoted lines; if a token appears on more than one line
    # (e.g. req 3 maps both "A4 paper" and "printer paper" onto A4), pinning is ambiguous
    # — skip it rather than create duplicate/wrong lines.
    token_counts = {}
    for m in _QUOTE_BLOCK_RE.finditer(response_text):
        t = _canon_item(m.group("name"))
        token_counts[t] = token_counts.get(t, 0) + 1

    def fix(m):
        name, unit, suffix = m.group("name").strip(), m.group("unit"), m.group("suffix") or ""
        qty, price = int(m.group("qty").replace(",", "")), float(m.group("price"))
        if token_counts.get(_canon_item(name), 0) > 1:
            return m.group(0)  # ambiguous (same canon on multiple lines) — don't pin
        req = requested.get(_canon_item(name))
        if req is None or req == qty:
            return m.group(0)
        gross = round(price * req, 2)
        rate = _bulk_discount_rate(req)
        disc = round(gross * rate, 2)
        net = round(gross - disc, 2)
        disc_line = (f"Discount: {int(round(rate * 100))}% (${disc:,.2f})" if rate > 0
                     else "Discount: 0% ($0.00) - No Discount Applied.")
        print(f"WARN (_finalize_customer_response): corrected {name} quantity {qty} -> {req} "
              f"to match the customer's request")
        return (f"{name}: {req:,} {unit} at ${price:.2f} each{suffix}\n"
                f"Gross Amount: ${gross:,.2f}\n{disc_line}\nNet Amount: ${net:,.2f}")

    return _QUOTE_BLOCK_RE.sub(fix, response_text)


# Section markers that must each begin their own paragraph (a blank line before them).
# The model sometimes runs these onto the greeting/intro line — especially when every
# item is unavailable — producing "...order request. Unfortunately, ..." with no spacing.
_SECTION_MARKERS = (
    "Unfortunately,",
    "The total cost for your order is as follows:",
    "Please note that your",
    "We are unable to fulfill this order at this time",
    "Best Regards,",
)

# Section formatting
def _normalize_paragraph_spacing(text: str) -> str:
    """Ensure each known section marker starts a new paragraph (blank line before it),
    so the greeting, quote, totals, notes, unavailable list, and closing stay visually
    separated even when the model crams them together."""
    for marker in _SECTION_MARKERS:
        text = re.sub(r"[ \t]*\n*[ \t]*" + re.escape(marker), "\n\n" + marker, text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

# Finalize customer response
def _finalize_customer_response(raw_text: str, request_text: str, as_of_date: str) -> str:
    """
    Validate the orchestrator's final answer before it reaches the customer:
      1. If it leaks internal code/tool invocations, recompose it into clean prose.
      2. Strip internal operational-uncertainty / hedging / stock-disclosure clauses.
      3. Never mention restocking — convert restock phrasing to a delivery-date note.
      4. Strip Markdown markup (**bold**, headings) so the message is plain text.
      5. A dateless delivery note routes its item(s) to the "currently unavailable"
         section; an item with a delivery date is not also listed as unavailable;
         unavailable bullets are item-name-only (no stock wording / ambiguous text).
      6. Normalize paragraph spacing so sections stay visually separated.
    """
    text = raw_text.strip()
    if _contains_internal_code(text):
        print("WARN (_finalize_customer_response): internal code detected in final answer; recomposing.")
        text = _recompose_customer_response(text, request_text, as_of_date)
    text = _strip_restock_wording(text)
    scrubbed = _scrub_operational_uncertainty(text)
    if scrubbed != text:
        print("WARN (_finalize_customer_response): removed internal operational/uncertainty language.")
    cleaned = _strip_markdown(scrubbed)
    cleaned = _drop_whole_order_decline_when_quoted(cleaned)
    cleaned = _reroute_dateless_delivery(cleaned)
    cleaned = _dedupe_delivered_from_unavailable(cleaned)
    cleaned = _dedupe_quoted_from_unavailable(cleaned)
    cleaned = _normalize_unavailable_bullets(cleaned)
    cleaned = _ensure_delivery_or_notice(cleaned)
    cleaned = _pin_quantities(request_text, cleaned)   # quoted qty must match the request
    cleaned = _recompute_totals_from_lines(cleaned)
    return _normalize_paragraph_spacing(cleaned).strip()

# Domain lexicon of discriminating item keywords (catalog attributes / product nouns)
# plus common customer terms for items we don't stock — so a dropped request item
# (e.g. "A3 paper", "balloons", "tickets") is still detected by the completeness check.
_ITEM_KEYWORDS = {
    # paper types / attributes
    "a4", "a3", "letter-sized", "cardstock", "colored", "glossy", "matte", "recycled",
    "eco-friendly", "poster", "banner", "kraft", "construction", "wrapping", "glitter",
    "decorative", "letterhead", "legal", "crepe", "photo", "uncoated", "butcher",
    "heavyweight", "patterned", "cardboard", "printer", "copy",
    # products / non-catalog customer terms
    "plate", "cup", "napkin", "cover", "envelope", "notepad", "invitation",
    "flyer", "streamer", "washi", "folder", "balloon", "ticket", "sticker",
}


def extract_item_keywords(text: str) -> set:
    """Best-effort: return the set of known item keywords present in `text`. Matches
    whole words and simple plurals. This is a heuristic completeness signal, not a
    parser, so it can miss items it has no keyword for."""
    t = (text or "").lower()
    return {
        kw for kw in _ITEM_KEYWORDS
        if re.search(r"\b" + re.escape(kw) + r"(?:e?s)?\b", t)
    }

# Semantic check to resolve ambiguous messages from LLM based on test results
def _llm_confirm_completeness(request_text: str, response_text: str) -> bool:
    """Semantic confirmation: ask the model which requested items the response fails to
    address. Understands synonyms and catalog remapping (e.g. "printer paper" addressed
    by quoting "A4 paper"), so it can veto keyword false positives. Fails OPEN if the
    checker errors, so a checker hiccup can't drop a good response."""
    instruction = (
        "Compare a customer's paper-supply REQUEST with our customer-facing RESPONSE.\n"
        "List ONLY the requested items that the RESPONSE does not address in ANY way.\n"
        "An item COUNTS AS ADDRESSED (do NOT list it) if the response does any of:\n"
        "  - quotes/prices it (as a line item or in the totals), OR\n"
        "  - names it in the 'currently unavailable' section, OR\n"
        "  - gives it a delivery date, OR\n"
        "  - maps it to a catalog product under a different name. Customers describe items "
        "loosely; treat these as the SAME item: 'printer paper'/'white printer paper'/"
        "'standard printer paper' = A4 paper or Standard copy paper; 'colorful/colored "
        "construction paper' = Construction paper; 'colorful/colored cardstock' = Cardstock "
        "or Colored paper; 'cardboard' = Cardstock; ignore color/size/quality adjectives "
        "(white, colorful, high-quality, A4, A3) when matching.\n"
        "Only list an item if NONE of its words appear anywhere in the response. When in "
        "doubt, treat it as addressed (do NOT list it).\n"
        'Reply with ONLY JSON: {"missing": ["<item>", ...]}  (empty list if all addressed).\n\n'
        f"REQUEST:\n{request_text}\n\nRESPONSE:\n{response_text}"
    )
    try:
        result = model.generate(
            [{"role": "user", "content": [{"type": "text", "text": instruction}]}]
        )
        content = result.content if hasattr(result, "content") else str(result)
        match = re.search(r"\{.*\}", str(content), re.DOTALL)
        missing = [str(x) for x in (json.loads(match.group(0)).get("missing", []) if match else [])]
    except Exception as e:
        print(f"WARN (validate_response_completeness): checker failed, assuming complete: {e}")
        return []
    if missing:
        print(f"WARNING (validate_response_completeness): response does not address: {missing}")
    return missing


# Ensure final response is complete
def validate_response_completeness(request_text: str, response_text: str) -> list:
    """Return the list of requested items the response fails to address (empty == complete).

    Extract item names from the request and the response via simple keyword matching and
    compare them; any request keyword not found in the response is a suspected gap:
        request_items  = extract_item_keywords(request_text)
        response_items = extract_item_keywords(response_text)
        missing_items  = request_items - response_items
    If nothing is missing, the response is complete. If the keyword pass suspects a gap,
    confirm semantically with the model (which vetoes false positives from catalog
    remapping / items acknowledged as unavailable / color-size synonyms) and return the
    confirmed missing items."""
    request_items = extract_item_keywords(request_text)
    response_items = extract_item_keywords(response_text)
    missing_items = request_items - response_items
    if not missing_items:
        return []  # keyword check found every requested item addressed — no model call
    # Keyword pass suspects a gap; confirm semantically to avoid false positives.
    return _llm_confirm_completeness(request_text, response_text)


def _clean_item_name(name: str) -> str:
    """Turn a raw LLM missing-item phrase into a presentable item name: drop a leading
    quantity / "of" / "%", and any unit words."""
    s = re.sub(r"^\s*(?:[\d,]+|%)\s*", "", str(name)).strip()
    s = re.sub(r"^(?:sheets?|reams?|units?|rolls?|packs?|packets?|boxes?|of)\s+", "", s, flags=re.I)
    s = re.sub(r"\b(?:sheets?|reams?|units?|rolls?|packs?|packets?|boxes?)\b", "", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip().strip(".")


_CANON_ADJ_RE = re.compile(
    r"\b(?:white|black|colou?red|colou?rful|bright|high[- ]?quality|premium|standard|"
    r"plain|assorted|various|sturdy|heavy|heavyweight|light|recycled|decorative|adhesive|"
    r"in|of|for|the|with|colou?rs?|colou?r|sizes?|signage|quality)\b", re.IGNORECASE)


def _canon_item(name: str) -> str:
    """Canonical key for dedupe/matching: lowercase, strip color/quality adjectives and the
    generic word 'paper', so 'of glossy A4 paper' and 'Glossy paper' collapse to the same
    key while distinct items (glossy vs matte) stay different. Falls back to keeping the
    size token (a4/a3/...) so generic papers never collapse to "" and collide."""
    base = re.sub(r"[^a-z0-9 ]", " ", _clean_item_name(name).lower())
    base = re.sub(r"\s+", " ", base).strip()
    strong = _CANON_ADJ_RE.sub("", base)
    strong = re.sub(r"\b(?:a4|a3|a5|letter|legal)\b", "", strong)
    strong = re.sub(r"\bpaper\b", "", strong)
    strong = re.sub(r"\s+", " ", strong).strip()
    if strong:
        return strong
    # All distinguishing words were adjectives/size (e.g. "A4 white paper", "Colored
    # paper"): keep the size/color token (minus generic "paper") so "a4" != "colored".
    fb = re.sub(r"\b(?:paper|sheets?|reams?|units?|rolls?|packs?|packets?|boxes?)\b", "", base)
    return re.sub(r"\s+", " ", fb).strip() or base


def _ensure_unavailable_section(text: str, missing_names: list) -> str:
    """Append genuinely-missing items to the 'currently unavailable' section so coverage
    is guaranteed even if the model dropped them (creates the section if absent). Dedupes
    canonically against quoted items, existing bullets, and each other, so it cannot
    create duplicate or garbled bullets."""
    present = set()
    for m in _QUOTE_ITEM_RE.finditer(text):
        present.add(_canon_item(m.group(1)))
    for line in text.splitlines():
        bm = re.match(r"\s*-\s*(.+)$", line)
        if bm:
            present.add(_canon_item(bm.group(1)))
    names = []
    for n in missing_names:
        clean = _clean_item_name(n)
        key = _canon_item(n)
        if clean and key and key not in present:
            names.append(clean)
            present.add(key)
    if not names:
        return text
    print(f"WARN (_finalize_customer_response): appending unaddressed item(s) to "
          f"unavailable section: {names}")
    bullets = [f"- {n}" for n in names]
    lines = text.splitlines()
    hdr = next((i for i, l in enumerate(lines) if _UNAVAIL_HEADER_RE.search(l.strip())), None)
    if hdr is not None:
        last = max(i for i, l in enumerate(lines) if l.lstrip().startswith("-"))
        lines[last + 1:last + 1] = bullets
        return "\n".join(lines)
    block = "\n".join([_UNAVAIL_HEADER, *bullets, _UNAVAIL_FOOTER])
    m = re.search(r"\n\s*Best Regards,", text)
    if m:
        return text[:m.start()] + "\n\n" + block + text[m.start():]
    return text + "\n\n" + block



def call_multi_agent_system(request_text: str, as_of_date: str) -> str:
    """Entry point used by run_test_scenarios. Returns the final customer-facing quote text."""
    # Reset memory between requests so context doesn't leak.
    orchestrator.memory.steps = []
    for sub in (inventory_agent, quoting_agent, ordering_agent):
        sub.memory.steps = []

    # Reset the CodeAgent sandbox VARIABLE state too. run() only does state.update(), so
    # variables left from the previous request (e.g. quote_items, parsed lists) would
    # otherwise persist and bleed items into the next request's quote (cross-request
    # contamination). Keep only the executor's internal keys (__name__, _print_outputs, …).
    if hasattr(orchestrator, "python_executor") and hasattr(orchestrator.python_executor, "state"):
        ex_state = orchestrator.python_executor.state
        for key in [k for k in ex_state if k != "__name__" and not k.startswith("_")]:
            del ex_state[key]

    # Preload helpers into the orchestrator's sandbox. run() injects self.state into the
    # executor namespace. `json` avoids "variable `json` is not defined". `get_cash_balance`
    # gives a RELIABLE float for the affordability decision, so the orchestrator never has
    # to parse the ordering agent's free-text report (which varies and breaks string
    # parsing / subscripting).
    orchestrator.state["json"] = json
    orchestrator.state["get_cash_balance"] = get_cash_balance

    prompt = f"""
You are the Munder Difflin sales orchestrator. A customer sent this request on {as_of_date}:

\"\"\"{request_text}\"\"\"

You can call worker agents as Python functions inside code blocks. Each worker agent
takes EXACTLY ONE positional argument: a single task STRING. Never pass a second
positional argument (e.g. quoting_agent("...", {{}}) or quoting_agent("...", [{{...}}])
will raise a TypeError). If you need to pass structured data such as an item list,
embed it as JSON text INSIDE the one task string. Examples:
  stock_info = inventory_agent("check stock of A4 paper as of {as_of_date}")
  quote = quoting_agent('calculate quote total for these items as of {as_of_date}: '
                        '[{{"item_name": "A4 paper", "quantity": 200}}, '
                        '{{"item_name": "Cardstock", "quantity": 100}}]')
  result = ordering_agent('record sale as of {as_of_date} for these line items: '
                          '[{{"item_name": "A4 paper", "quantity": 200, "total_price": 9.50}}]')

Each worker agent RETURNS a natural-language TEXT report (a plain string), NOT a dict or
JSON object. NEVER subscript or index a worker's return value — e.g.
financial_health_check_response['cash_balance'] or quote['total'] will raise
"TypeError: string indices must be integers". Instead, READ the number you need from the
text (e.g. the report says "cash balance of $41,466.63", so use 41466.63), or ask the
worker to state just that value. Do your own arithmetic on the plain numbers you read.

OFFICIAL PAPER CATALOG (use EXACT item_name strings from this list; if a
customer describes something not in the catalog, suggest the closest match):
{CATALOG_TEXT}

Workflow:

  1. Parse the request into a list of {{item_name, quantity}} pairs using the catalog
     above. Do NOT ask any agent for the catalog — it is provided inline above.
     UNITS: catalog prices are per SHEET (paper) or per UNIT (product). When the
     customer states a bulk packaging unit (e.g. "500 reams", "20 boxes"), record the
     RAW quantity and that unit as {{item_name, quantity, unit}} — do NOT multiply the
     quantity yourself. calculate_quote_total converts the unit to base units
     deterministically (1 ream = 500, 1 case/carton = 5000, 1 box = 10, etc.) before
     pricing, so reams are never priced at the per-sheet rate. If quantity is already
     in base units, omit unit (or use "sheet"/"unit"). If the tool returns a
     "unit_warning" (unrecognized unit), do NOT quote that line at face value — flag
     the unit mismatch and ask the customer to confirm the exact quantity and unit.
     Capture EVERY item the customer asks for, even ones not in the catalog above.
     Never silently drop a requested item. Classify each:
       - quotable: maps to a catalog item. Apply these MAPPING RULES (first match wins);
         IGNORE color/size/quality adjectives (white, colored, colorful, assorted,
         high-quality, premium, sturdy, heavy, A4, A3, A5, letter) — they do NOT change
         which catalog item it is:
           "printer paper" / "printing paper" / "copy paper" / "office paper" /
             "white paper" / "plain paper"                       -> A4 paper
           "standard copy/printer paper"                         -> Standard copy paper
           "cardstock" (any adjective) / "cardboard" / "card stock" -> Cardstock
           "construction paper" (any color)                      -> Construction paper
           "poster paper" / "poster board"                       -> Poster paper
           "glossy ..." -> Glossy paper;  "matte ..." -> Matte paper;
           "colored/colorful paper" -> Colored paper;  "photo ..." -> Photo paper
         NEVER substitute an unrelated decorative/specialty item (Glossy, Glitter, Photo,
         Banner) for a generic office/printing request. If unsure between two, prefer the
         plain office-paper entry the rules name; do not invent a mapping.
       - unavailable: no reasonable catalog match (e.g. balloons, tickets, cardboard for
         signage). It MUST still be acknowledged in the "currently unavailable" section —
         never dropped.

  2. Ask inventory_agent to check current stock for each item as of {as_of_date}.
     Check and restock against the BASE-UNIT quantity (e.g. 500 reams = 250,000 sheets),
     not the raw packaging count. If stock is insufficient, ask inventory_agent to
     restock_item enough units to cover the order plus a small buffer. You can batch
     these into one delegation.
     CRITICAL: the buffer applies ONLY to the internal restock order. The quantity you
     QUOTE and RECORD for each item must be EXACTLY what the customer requested (in base
     units) — never the buffered/restock amount, never a stock-limited amount. Do not add
     to or reduce the customer's requested quantity in the quote.

  3. Ask quoting_agent to price the EXACT item list you parsed in step 1. Pass that
     list to calculate_quote_total as a JSON array of {{"item_name": "...",
     "quantity": N, "unit": "..."}} — include "unit" whenever the customer used a bulk
     unit (e.g. "ream", "box"); omit it when quantity is already in base units. The
     quote must contain those items ONLY — no additions, removals, or substitutions.
     You may also ask quoting_agent to lookup_quote_history with relevant search terms
     (job, event, item keywords), but that is for PRICE REFERENCE ONLY: never copy item
     names or quantities from historical or similar past quotes into this order.
     calculate_quote_total applies bulk discounts automatically (tiers: 5% at 100
     units, 10% at 500, 15% at 1000) and returns JSON with per-line "net" values, the
     CONVERTED base-unit "quantity" for each line, and top-level "subtotal",
     "total_discount", and "total" fields. Capture these EXACT numbers — they are the
     authoritative pricing for THIS request and you must reuse them verbatim in the
     final answer. Use each line's returned base-unit "quantity" for recording the sale
     in step 4.

  4. Affordability + recording:
     (a) For the affordability decision, get the cash balance as a RELIABLE number by
         calling the preloaded helper directly in your code:
             cash_balance = get_cash_balance("{as_of_date}")   # returns a float
         Do NOT ask the ordering agent for it and do NOT parse any text/JSON for it.
         Use cash_balance for your INTERNAL decision only (never repeat it to the
         customer). The company can afford the order only if cash_balance minus any
         restock cost stays at or above zero.
     Then ask ordering_agent to:
     (b) If healthy, record_sale, passing the priced line items as JSON
         ([{{"item_name": "...", "quantity": N, "total_price": net_from_step_3}}, ...])
         and as_of_date={as_of_date}. Use the base-unit quantities.
         record_sale REFUSES any line whose quantity exceeds available stock (returning
         "insufficient_stock") to prevent negative inventory. If a line is refused,
         restock enough to cover it (step 2) and record_sale again. If it still cannot
         be covered, that item was NOT sold — do not tell the customer it was purchased;
         present it via the restocking-delivery line or the "currently unavailable"
         section instead.
     If (and ONLY if) the actual cash_balance figure shows cash would go negative,
     do NOT record the sale.

  5. Call final_answer(...) EXACTLY ONCE, passing a single composed, natural-language
     string addressed to the customer. The string must include:
       - Begin with this EXACT greeting and intro line, so every response opens
         consistently:
             Dear Customer,

             Thank you for your order request. Here is the quote for your requested items:
       - End with this EXACT closing, so every response signs off consistently:
             Best Regards,
             Munder Difflin Sales Team
       - Separate EVERY section with a blank line: the greeting, the intro line, each
         quoted item block, the totals block, any restock note, the "currently
         unavailable" section, and the closing. Even when ALL items are unavailable,
         keep the greeting and intro on their own lines, then a blank line, then the
         unavailable section — never run a section onto the greeting/intro line.
       - The totals must cover EXACTLY the displayed line items — no more, no less. Pass
         to calculate_quote_total ONLY the items you are actually quoting (each shown as a
         full line item); do NOT include unavailable items, and do NOT pre-multiply a bulk
         unit and ALSO pass the unit (that double-counts). The displayed line items' Gross
         Amounts MUST add up to the Gross Subtotal and their Net Amounts to the Net Grand
         Total. If a total looks far larger than the visible line items, you have included
         something you should not have — re-price using only the quoted items.
       - List each quoted item as its OWN block, separated from the next by a blank
         line, in this EXACT labeled format (use calculate_quote_total's per-line fields
         verbatim):
             [Item name]: [quantity] [units] at $[unit_price] each
               Gross Amount: $[gross]
               Discount: [discount_rate as %]% ($[discount])
               Net Amount: $[net]
         Map the fields directly: Gross Amount = "gross", the percentage = "discount_rate"
         (e.g. 0.10 -> 10%), the amount = "discount", Net Amount = "net". If a line has no
         discount, show "Discount: 0% ($0.00) - No Discount Applied.".
         If a quoted item is a SUBSTITUTE for something the customer named, append
         " (alternative for [customer's original item])" to that item's first line, e.g.:
             Cardstock: 1000 sheets at $0.15 each (alternative for matte paper)
               Gross Amount: $[gross]
               Discount: [discount_rate as %]% ($[discount])
               Net Amount:  $[net]
       - Then the totals, introduced by this EXACT lead-in line (always include it, so
         every quote is consistent):
             The total cost for your order is as follows:
               Gross Subtotal: $[subtotal]
               Discount Applied: $[total_discount]
               Net Grand Total: $[total]
         copied EXACTLY from THIS request's calculate_quote_total result (use these EXACT
         labels: "Gross Subtotal" = "subtotal" = sum of the per-line Gross Amount;
         "Discount Applied" = "total_discount" = sum of the per-line Discount; "Net Grand
         Total" = "total" = sum of the per-line Net Amount). Do NOT recompute, re-add,
         round, or carry over numbers from any prior request. Net Grand Total must equal
         Gross Subtotal minus Discount Applied because those are the exact values the tool
         returned.
       - Every line that mentions quantities or a delivery date MUST NAME the specific
         item — NEVER write "1000 units" / "400 units will arrive" without saying which
         item. The response must still contain the standard greeting, the line items, and
         the totals — never replace them with a bare list of "N units" status lines.
       - ALWAYS include a single ORDER-LEVEL delivery line after the totals whenever at
         least one item is being fulfilled (quoted) — even if every item is in stock
         (e.g. request 10 should still show a delivery date). Use this EXACT format:
             Please note that your order is expected to be delivered by [date].
         [date] is for the WHOLE order = the FURTHEST-OUT expected delivery across ALL
         quoted items (in-stock items plus any that arrive later). Use ONE date for the
         whole order; do NOT write separate per-item delivery notes. Obtain delivery ETAs
         from ordering_agent (check_supplier_eta) and take the LATEST. Mention ONLY the
         date — never restocking, stock, or internal logistics. If a delivery date truly
         cannot be determined, instead write: "Please note that you will be notified in the
         future when your [item names] will be delivered."
       - Two situations for an item that is not immediately on hand:
         (i) It WILL ARRIVE on a SPECIFIC calendar date: treat it as a normal QUOTED item
             (full line item, quantity/unit price/Gross/Discount/Net). Its later arrival is
             reflected in the single ORDER-LEVEL delivery date above (the furthest-out
             date) — do NOT add a separate per-item delivery note, and never mention
             restocking, stock, or internal logistics.
         (ii) It has NO specific delivery date, or cannot be fulfilled (stock too low to
             cover the full requested quantity, or not in the catalog): do NOT quote it and
             do NOT include it in the order delivery date — list it in the "currently
             unavailable" section below.
         NEVER write a free-form stock/fulfillment sentence between or beside the quoted
         items, and NEVER disclose internal stock counts, quantities, or any negative
         stock wording ("out of stock", "insufficient stock", "stock levels", "stock
         issues", "stock insufficiency", "could not be sold", "you will be notified").
         Every delayed/unavailable item appears ONLY as a delivery note (path i, specific
         date) or in the "currently unavailable" section (path ii) — nowhere else. If the
         FULL requested quantity of an item cannot be fulfilled, it is path (ii).
       - PARTIAL FULFILLMENT: if only part of a requested quantity is available now and
         the remainder will arrive on a specific date, you MAY fulfill it partially. State
         it ONLY in this form, naming the quantity FULFILLED (never the shortfall):
             Please note that only [X] units of [Item] were fulfilled; the remaining
             portion of your order will be fulfilled by [date].
         where [X] is the quantity fulfilled now and [date] is when the remainder arrives.
         NEVER reveal how many units are short/remaining/unavailable, and NEVER use stock
         or ordering wording ("due to stock limitations", "an order for N units is on the
         way", "confirmed for delivery", etc.). The customer learns ONLY what was fulfilled
         and the delivery date for the remainder. If the remainder has NO date, do not
         partially fulfill — list the item in the "currently unavailable" section instead.
         Otherwise (full quantity available now), fulfill the FULL requested quantity or
         none — never silently record a reduced quantity without the note above.
       - Professional, concise tone. If unfulfilled, explain why (e.g., item not
         in catalog, insufficient stock that could not be restocked, or affordability).
       - MANDATORY COVERAGE — acknowledge EVERY item in the customer's request. For each
         requested item you MUST do exactly one of:
           (1) provide a quote with pricing (show it as a line item), OR
           (2) explain why it cannot be fulfilled by listing it in the "currently
               unavailable" section (not in catalog, insufficient stock, no delivery
               date, etc.).
         NEVER silently ignore or omit a requested item. Before you finalize, re-read the
         ORIGINAL request and verify that EVERY item the customer named appears either as a
         quoted line item or in the unavailable section — count them and check none is
         missing. Conversely, do NOT invent or quote any item the customer did not request.
         Do NOT hallucinate for this.
       - If any requested item cannot be fulfilled (no specific delivery date, stock too
         low to cover the full quantity, or not in the catalog), list them together AFTER
         the quoted items in this EXACT format — a header, one bullet naming EACH item (the
         item NAME ONLY), then the closing line:
             Unfortunately, the following item(s) are currently unavailable:
             - [item name]
             - [item name]
             Please place your order for these item(s) at a later time.
         Replace [item name] with the customer's ACTUAL requested item name. NEVER add a
         reason, alternative, date, or any stock wording to a bullet ("out of stock",
         "insufficient", "stock issues", "not in catalog", etc.) — the bullet is ONLY the
         item's name. NEVER put non-item text (sentences, explanations, internal reasoning
         like "order contained some items that could not be sold") in a bullet; each bullet
         is exactly one requested item name. An item that is QUOTED (appears as a line
         item / is included in the totals) must NEVER also appear here — an item is either
         quoted OR unavailable, never both. Items with a specific delivery date do NOT go
         here (they are covered by the order delivery date above). If NO items are
         unavailable, OMIT this whole section — do NOT write the header with "None", "N/A",
         or an empty bullet.
     The affordability decision (whether to record the sale) is INTERNAL and must be
     based on the actual cash_balance figure from step 4 — never on an invented or
     paraphrased financial state, and never claim the balance is negative/zero unless
     the real figure is in fact <= 0. The customer-facing message itself must NOT
     disclose the company's cash position, financial health, or internal systems. If an
     order cannot be fulfilled for affordability reasons, decline the WHOLE order with
     exactly "we are unable to fulfill this order at this time" (even if some items are
     individually available) — never mention cash, cash flow, cash position, funds,
     budget, affordability, or finances, and never give a financial reason ("due to our
     cash position", etc.). After that statement, invite the customer to resubmit their
     order: include a specific resubmission date ONLY if it is known when Munder Difflin
     will be able to afford the order; if that date is not available, simply ask the
     customer to resubmit their order at a later date (give no reason).
     MUTUALLY EXCLUSIVE: the whole-order decline ("we are unable to fulfill this order at
     this time" + resubmit invitation) is used ONLY when NOTHING is being fulfilled. When
     you decline the whole order, the message contains ONLY the greeting, that decline
     sentence, the resubmit invitation, and the closing — NO quoted line items, NO restock
     /delivery notes, NO totals. Conversely, if ANY item is quoted or being restocked
     (a delivery date is given), the order is being fulfilled — do NOT include the
     whole-order decline. Never promise a delivery date and then say the order cannot be
     fulfilled.

Rules:
  - Use EXACT item names from the catalog in every tool call.
  - Use {as_of_date} as the date in every dated operation.
  - The argument to final_answer MUST be clean prose the customer can read directly.
    It must NEVER contain code, code fences (triple backticks), <code> tags, inline
    backticks, pseudo-code, conditionals (e.g. "if financial_health.is_healthy:"),
    variable names, JSON, or any reference to agents, tools, or function calls
    (e.g. inventory_agent(...), quoting_agent(...), ordering_agent(...)). All of that
    is internal implementation and must stay out of the customer-facing message.
  - Do all stock checks, quoting, and recording by ACTUALLY executing the agent calls
    in your code steps — do not merely describe or plan them in the final answer.
  - Call each worker agent with ONE positional string argument only. Put any item
    lists or numbers as JSON inside that string. Do NOT pass a dict or list as a second
    positional argument and do NOT use an additional_args parameter.
  - Base the affordability decision on the actual cash_balance figure from
    financial_health_check; never invent or paraphrase a financial state. The
    customer-facing message must not editorialize, disclose, or reference the company's
    cash position or financial condition at all.
  - Copy the exact subtotal, total_discount, and total numbers from calculate_quote_total.
    Do not recompute, paraphrase, or reuse figures from a previous request. Every
    line-item and total in the quote must come from this request's tool output.
  - The final answer must read as a professional letter or quote from Munder Difflin to
    the customer. Do not ask follow-up questions, do not reference internal systems or
    cash positions, and do not use assistant-style prompts (e.g. "Would you like me to
    take any further actions?", "Let me know if I should..."). For unfulfilled orders,
    the explanation must be customer-appropriate (e.g. "we are unable to fulfill this
    order at this time") rather than exposing internal state (e.g. "the financial health
    check shows no cash").
  - Explain operational constraints only in terms of the customer's delivery. Do NOT 
    reference inventory levels, inventory monitoring, inventory managment, restocking logistics beyond
    the delivery date, constraints on supply, or the company's ability to fulfill the current 
    order or a future order. (e.g. never write statements similar to "it is crucial we keep
    monitoring the inventory closely").  State facts about the delivery confidently and positively.
  - Before finalizing, verify the quoted line items match — by item name and quantity —
    the item list you parsed from THIS customer's request in step 1. If
    calculate_quote_total returned different items or quantities, re-issue it with the
    correct list and use the corrected result. The quote must never contain an item the
    customer did not request.
  - Write the final answer in PLAIN TEXT only. Do NOT use Markdown or any markup:
    no **bold** or asterisks, no backticks, no "#" headings, no tables. Item names,
    labels, and totals must appear as ordinary text (e.g. "A4 paper:" not "**A4 paper**",
    "Subtotal:" not "**Subtotal:**").
"""
    # The model occasionally emits output smolagents can't parse ("Error in generating
    # model output: Extra data ..."). Retry once on any run failure, then fall back to a
    # clean customer message so a raw error never reaches the customer (or the CSV).
    last_err = None
    for attempt in range(2):
        try:
            raw = orchestrator.run(prompt)
            final = _finalize_customer_response(str(raw), request_text, as_of_date)
            # Binding completeness check: if any requested item is unaddressed, append it
            # to the "currently unavailable" section so no item is ever silently dropped.
            missing = validate_response_completeness(request_text, final)
            if missing:
                final = _normalize_paragraph_spacing(_ensure_unavailable_section(final, missing))
            return final
        except Exception as e:
            last_err = e
            print(f"WARN (call_multi_agent_system): attempt {attempt + 1} failed: {e}")
            orchestrator.memory.steps = []
            for sub in (inventory_agent, quoting_agent, ordering_agent):
                sub.memory.steps = []
    print(f"ERROR (call_multi_agent_system): giving up after retries: {last_err}")
    return (
        "Dear Customer,\n\n"
        "Thank you for your order request. We are unable to process your order at this "
        "time.\n\n Please resubmit your order at a later date.\n\n"
        "Best Regards,\n"
        "Munder Difflin Sales Team"
    )


# Run your test scenarios by writing them here. Make sure to keep track of them.

def run_test_scenarios():
    
    print("Initializing Database...")
    init_database(db_engine)
    try:
        quote_requests_sample = pd.read_csv("quote_requests_sample.csv")
        quote_requests_sample["request_date"] = pd.to_datetime(
            quote_requests_sample["request_date"], format="%m/%d/%y", errors="coerce"
        )
        quote_requests_sample.dropna(subset=["request_date"], inplace=True)
        # reset_index so the loop's positional `idx` matches the date-sorted order;
        # without this, request_id = idx + 1 uses the pre-sort index and mislabels
        # same-date rows (the CSV request_id column comes out scrambled).
        quote_requests_sample = quote_requests_sample.sort_values("request_date").reset_index(drop=True)
    except Exception as e:
        print(f"FATAL: Error loading test data: {e}")
        return

    # Get initial state
    initial_date = quote_requests_sample["request_date"].min().strftime("%Y-%m-%d")
    report = generate_financial_report(initial_date)
    # Round to cents — these are dollar amounts and should carry 2 decimal places.
    current_cash = round(report["cash_balance"], 2)
    current_inventory = round(report["inventory_value"], 2)

    ############
    ############
    ############
    # INITIALIZE YOUR MULTI AGENT SYSTEM HERE
    ############
    ############
    ############

    results = []
    for idx, row in quote_requests_sample.iterrows():
        request_date = row["request_date"].strftime("%Y-%m-%d")

        print(f"\n=== Request {idx+1} ===")
        print(f"Context: {row['job']} organizing {row['event']}")
        print(f"Request Date: {request_date}")
        print(f"Cash Balance: ${current_cash:.2f}")
        print(f"Inventory Value: ${current_inventory:.2f}")

        # Process request
        request_with_date = f"{row['request']} (Date of request: {request_date})"

        ############
        ############
        ############
        # USE YOUR MULTI AGENT SYSTEM TO HANDLE THE REQUEST
        ############
        ############
        ############

        try:
            response = call_multi_agent_system(request_with_date, request_date)
        except Exception as e:
            response = f"[ERROR: agent system failed: {e}]"
            print(response)

        # Update state
        report = generate_financial_report(request_date)
        current_cash = round(report["cash_balance"], 2)
        current_inventory = round(report["inventory_value"], 2)

        print(f"Response: {response}")
        print(f"Updated Cash: ${current_cash:.2f}")
        print(f"Updated Inventory: ${current_inventory:.2f}")

        results.append(
            {
                "request_id": idx + 1,
                "request_date": request_date,
                "cash_balance": current_cash,
                "inventory_value": current_inventory,
                "response": response,
            }
        )

        time.sleep(1)

    # Final report
    final_date = quote_requests_sample["request_date"].max().strftime("%Y-%m-%d")
    final_report = generate_financial_report(final_date)
    print("\n===== FINAL FINANCIAL REPORT =====")
    print(f"Final Cash: ${final_report['cash_balance']:.2f}")
    print(f"Final Inventory: ${final_report['inventory_value']:.2f}")

    # Save results — format the dollar columns with 2 decimal places.
    pd.DataFrame(results).to_csv("test_results.csv", index=False, float_format="%.2f")
    return results


if __name__ == "__main__":
    results = run_test_scenarios()
