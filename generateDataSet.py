import json
import random

# --- Constants for Diversity ---
COLORS = ["Red", "Blue", "Green", "Black", "White", "Yellow", "Pink", "Navy", "Beige", "Grey"]
SIZES = ["S", "M", "L", "XL"]
MATERIALS = ["Cotton", "Polyester", "Wool", "Linen", "Silk", "Denim", "Leather"]
SEASONS = ["Summer", "Winter", "Spring", "Autumn", "All Season"]
FITS = ["Slim Fit", "Regular Fit", "Relaxed Fit", "Oversized"]
DESIGNS = ["Solid", "Striped", "Patterned", "Graphic", "Checkered"]

TOY_TYPES = ["Construction", "Doll", "Action Figure", "Board Game", "Electronic", "Puzzle", "Outdoor", "Educational"]
AGE_GROUPS = ["Toddler (1-3)", "Preschool (3-5)", "Kids (5-8)", "Pre-Teen (8-12)", "Teen (13+)"]

# --- Helper Functions ---
def generate_sku(product_id, attributes, category):
    """Generates a unique SKU ID based on attributes."""
    if category == "Apparel":
        # SKU format: PROD-COLOR-SIZE
        suffix = f"{attributes['color'][:3].upper()}-{attributes['size']}"
    else:
        # SKU format: PROD-TYPE-AGE
        suffix = f"{attributes['type'][:3].upper()}-{random.randint(100,999)}"
    return f"SKU-{product_id}-{suffix}"

def generate_apparel(index):
    category = "Apparel"
    sub = random.choice(["Men", "Women", "Kids"])
    
    # Dynamic titling for diversity
    mat = random.choice(MATERIALS)
    design = random.choice(DESIGNS)
    item_type = random.choice(["Shirt", "Trousers", "Jacket", "Dress", "Skirt", "Hoodie", "Blazer", "Jeans"])
    
    title = f"{design} {mat} {item_type}"
    desc = f"A {design.lower()} {item_type.lower()} made from high-quality {mat.lower()}. Perfect for {sub}."
    
    product_id = f"A{str(index).zfill(3)}"
    
    # Generate 2-4 Variants (SKUs) per product
    sku_list = []
    base_color = random.choice(COLORS) # Keep color consistent per product family usually, or vary it
    
    for _ in range(random.randint(2, 4)):
        size = random.choice(SIZES)
        sku_attribs = {
            "color": base_color,
            "size": size,
            "material": mat,
            "season": random.choice(SEASONS),
            "design": design,
            "fit": random.choice(FITS)
        }
        
        sku_item = {
            "sku_id": generate_sku(product_id, sku_attribs, category),
            "price": round(random.uniform(20.0, 150.0), 2),
            "stock_status": random.choice(["in_stock", "in_stock", "in_stock", "low_stock", "out_of_stock"]),
            "attributes": sku_attribs
        }
        sku_list.append(sku_item)

    return {
        "product_id": product_id,
        "title": title,
        "description": desc,
        "category": category,
        "subcategory": sub,
        "base_price": sku_list[0]['price'],
        "sku_list": sku_list
    }

def generate_toy(index):
    category = "Toys"
    sub = random.choice(["Boys", "Girls"]) # As per requirement
    
    t_type = random.choice(TOY_TYPES)
    age = random.choice(AGE_GROUPS)
    adjectives = ["Super", "Interactive", "Fun", "Ultimate", "Creative", "Learning", "Speedy"]
    
    title = f"{random.choice(adjectives)} {t_type} Set"
    desc = f"An engaging {t_type.lower()} designed for {sub}. Great for {age} children."
    
    product_id = f"T{str(index).zfill(3)}"
    
    # Toys usually have fewer variants (maybe just 1 or 2 versions)
    sku_list = []
    for _ in range(1):
        is_edu = True if t_type in ["Puzzle", "Educational", "Construction"] else random.choice([True, False])
        
        sku_attribs = {
            "age_group": age,
            "type": t_type,
            "educational": is_edu,
            "material": random.choice(["Plastic", "Wood", "Metal", "Soft Fabric"]),
            "color": random.choice(COLORS)
        }
        
        sku_item = {
            "sku_id": generate_sku(product_id, sku_attribs, category),
            "price": round(random.uniform(10.0, 80.0), 2),
            "stock_status": "in_stock",
            "attributes": sku_attribs
        }
        sku_list.append(sku_item)

    return {
        "product_id": product_id,
        "title": title,
        "description": desc,
        "category": category,
        "subcategory": sub,
        "base_price": sku_list[0]['price'],
        "sku_list": sku_list
    }

# --- Main Generation ---
dataset = []

# Generate 50 Apparel
for i in range(1, 51):
    dataset.append(generate_apparel(i))

# Generate 50 Toys
for i in range(1, 51):
    dataset.append(generate_toy(i))

# Write to file
file_name = "inventory_data.json"
with open(file_name, "w") as f:
    json.dump(dataset, f, indent=2)

print(f"Successfully generated {len(dataset)} items in '{file_name}'.")