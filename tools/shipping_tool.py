from typing import Type
import re
from pydantic import BaseModel, Field
from langchain_classic.tools import BaseTool

# 1. Define Input Schema
class ShippingInput(BaseModel):
    item_price: str = Field(description="The price of the item. Can be a number like 45.0 or formatted like $45.00")

# 2. Define the Class-Based Tool
class ShippingCalculatorTool(BaseTool):
    name: str = "shipping_calculator"
    description: str = "Calculates shipping cost based on item price. Use this AFTER finding the product price. Pass just the numeric price value."
    args_schema: Type[BaseModel] = ShippingInput

    def _run(self, item_price: str):
        # Extract numeric value from string (handles "$45.00", "45.0", "Price: $45", etc.)
        try:
            # Remove everything except digits and decimal point
            match = re.search(r'[\d]+\.?[\d]*', str(item_price))
            if match:
                price = float(match.group())
                shipping_cost = price * 0.10
                return f"The shipping cost for an item priced at ${price:.2f} is ${shipping_cost:.2f}"
            else:
                return f"Error: Could not extract a valid price from '{item_price}'. Please provide a numeric value."
        except Exception as e:
            return f"Error calculating shipping: {e}"

    def _arun(self, item_price: str):
        raise NotImplementedError("Async not implemented")