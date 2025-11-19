import json
import os
from database import SessionLocal, Recipe, init_db

# Helper function to handle NaN/NULL requirement
def clean_numeric_value(value):
    """Converts 'NaN' string or other invalid types to None (NULL) for database storage."""
    if isinstance(value, str) and value.lower() == "nan":
        return None
    try:
        if value is None:
            return None
        # Attempt to convert to float/int
        return float(value) if '.' in str(value) else int(value)
    except (ValueError, TypeError):
        # Invalid data found, return NULL
        return None

def load_data():
    """Reads JSON data, cleans it, and inserts it into the database."""
    print("Initializing database...")
    init_db() # Create tables
    db = SessionLocal()
    
    try:
        json_file_path = "US_recipes_null.Pdf.json" 
        
        if not os.path.exists(json_file_path):
             print(f"Error: JSON file not found at {json_file_path}")
             return

        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        records_to_add = []
        for key, record in data.items():
            if not isinstance(record, dict):
                continue
            
            # Applying NaN/NULL Handling here
            recipe_record = Recipe(
                title=record.get("title"),
                cuisine=record.get("cuisine"),
                description=record.get("description"),
                serves=record.get("serves"),
                
                # Clean numeric fields
                rating=clean_numeric_value(record.get("rating")),
                total_time=clean_numeric_value(record.get("total_time")),
                prep_time=clean_numeric_value(record.get("prep_time")),
                cook_time=clean_numeric_value(record.get("cook_time")),
                
                # Store the full nutrients object
                nutrients=record.get("nutrients") 
            )
            records_to_add.append(recipe_record)
            
        db.bulk_save_objects(records_to_add)
        db.commit()
        print(f"✅ Successfully loaded {len(records_to_add)} recipes into recipes.db.")
        
    except Exception as e:
        print(f"An error occurred during data loading: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    load_data()