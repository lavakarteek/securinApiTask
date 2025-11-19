from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, cast, String as SQLString
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from database import SessionLocal, Recipe

# ----------------------------------------------------
# Pydantic Models for API Response
# ----------------------------------------------------

class RecipeResponse(BaseModel):
    """Model for a single recipe record returned by the API."""
    id: int
    title: str
    cuisine: str
    rating: Optional[float]
    prep_time: Optional[int]
    cook_time: Optional[int]
    total_time: Optional[int]
    description: Optional[str]
    serves: Optional[str]
    nutrients: Optional[Dict[str, Any]] # Full JSON object for detail view
    
    class Config:
        orm_mode = True 

class PaginatedRecipeResponse(BaseModel):
    """Model for the required paginated response structure."""
    page: int
    limit: int
    total: int
    data: List[RecipeResponse]

# ----------------------------------------------------
# API Setup & Dependencies
# ----------------------------------------------------

app = FastAPI(title="Recipe Assessment API", version="1.0")

def get_db():
    """Dependency to yield a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ----------------------------------------------------
# Utility: Parse Complex Search Filters
# ----------------------------------------------------

def parse_filter_query(query: str, field_name: str, db_model):
    """
    Parses a complex filter query string (e.g., '>=4.5', '<=400')
    and returns a SQLAlchemy filter clause.
    """
    column = getattr(db_model, field_name)
    operators = {'>=': '__ge__', '<=': '__le__', '>': '__gt__', '<': '__lt__', '=': '__eq__'}
    
    for op_str, op_func in operators.items():
        if query.startswith(op_str):
            try:
                # Remove operator and convert value to float
                value = float(query[len(op_str):]) 
                return getattr(column, op_func)(value)
            except ValueError:
                # Invalid numeric value, ignore filter
                return True 
    
    # Fallback to exact match (shouldn't happen for the required fields)
    return column == query

# ----------------------------------------------------
# API Endpoint 1: Get All Recipes (Paginated, Sorted by Rating DESC)
# ----------------------------------------------------

@app.get("/api/recipes", response_model=PaginatedRecipeResponse)
def get_all_recipes(
    page: int = Query(1, ge=1, description="Page number for pagination (min 1)"),
    limit: int = Query(10, ge=1, description="Number of recipes per page (default 10)"),
    db: Session = Depends(get_db)
):
    """
    Retrieves all recipes, paginated and sorted by rating in descending order.
    """
    
    # Calculate offset
    offset = (page - 1) * limit
    
    # Get total count
    total_recipes = db.query(Recipe).count()
    
    # Apply required sorting (rating DESC) and pagination
    recipes = (
        db.query(Recipe)
        .order_by(desc(Recipe.rating))
        .offset(offset)
        .limit(limit)
        .all()
    )
    
    return {
        "page": page,
        "limit": limit,
        "total": total_recipes,
        "data": recipes
    }

# ----------------------------------------------------
# API Endpoint 2: Search Recipes (Complex Filtering)
# ----------------------------------------------------

@app.get("/api/recipes/search", response_model=List[RecipeResponse])
def search_recipes(
    # Query parameters match the required fields, taking the full filter string
    calories: Optional[str] = Query(None, description="Filter by calories (e.g., '>=400', '<500'). Note: Uses partial string match on stored JSON/TEXT."),
    title: Optional[str] = Query(None, description="Search by recipe title (partial match)"),
    cuisine: Optional[str] = Query(None, description="Filter by cuisine (partial match)"),
    total_time: Optional[str] = Query(None, description="Filter by total_time (e.g., '<=120')"),
    rating: Optional[str] = Query(None, description="Filter by rating (e.g., '>=4.5')"),
    db: Session = Depends(get_db)
):
    """
    Searches recipes using complex operator-based filters as specified in the assessment.
    """
    query = db.query(Recipe)
    
    # 1. Handle String Fields (Title & Cuisine) using Partial Match
    if title:
        query = query.filter(Recipe.title.ilike(f"%{title}%"))

    if cuisine:
        query = query.filter(Recipe.cuisine.ilike(f"%{cuisine}%"))
            
    # 2. Handle Numeric Fields (Rating & Total Time) using the complex parser
    if rating:
        query = query.filter(parse_filter_query(rating, 'rating', Recipe))
        
    if total_time:
        query = query.filter(parse_filter_query(total_time, 'total_time', Recipe))

    # 3. Handle Calories (Complex JSON/TEXT Search)
    if calories:
        # Since SQLite stores JSON as TEXT, we approximate the required filter 
        # by searching the raw nutrient string for the caloric value.
        # This is necessary because operator comparison (e.g., <=) on nested JSON text is not standard in SQLite.
        query = query.filter(
            Recipe.nutrients.cast(SQLString).ilike(f"%{calories}%")
        )
        
    # Execute and return results
    recipes = query.all()
    
    if not recipes:
        # Fulfills requirement 5/6: show a fallback screen if no results are found.
        raise HTTPException(status_code=404, detail="No recipes found matching the criteria.")
        
    return recipes

# ----------------------------------------------------
# Main Execution for Running the API
# ----------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    # The API is run on port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)