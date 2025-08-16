from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from config.database import get_db
from services.brand_service import BrandService
from schemas.brand import Brand, BrandCreate, BrandSummary
from utils.exceptions import BrandNotFoundError, ScrapingError

router = APIRouter(prefix="/brands", tags=["brands"])

@router.post("/", response_model=Brand, status_code=201)
async def create_brand(
    brand_data: BrandCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Create a new brand by providing a Shopify store URL.
    This will scrape the store and extract all available insights.
    
    - **website_url**: Valid Shopify store URL
    """
    try:
        service = BrandService(db)
        brand = service.create_brand(brand_data)
        return brand
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ScrapingError as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/", response_model=List[BrandSummary])
async def get_all_brands(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get all brands with summary information.
    
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    """
    service = BrandService(db)
    brands = service.get_all_brands(skip=skip, limit=limit)
    
    # Convert to summary format
    brand_summaries = []
    for brand in brands:
        brand_summaries.append(BrandSummary(
            id=brand.id,
            website_url=brand.website_url,
            brand_name=brand.brand_name,
            created_at=brand.created_at,
            total_products=len(brand.products),
            total_hero_products=len(brand.hero_products),
            total_faqs=len(brand.faqs)
        ))
    
    return brand_summaries

@router.get("/{brand_id}", response_model=Brand)
async def get_brand(brand_id: int, db: Session = Depends(get_db)):
    """
    Get detailed brand information by ID.
    
    - **brand_id**: Unique identifier for the brand
    """
    service = BrandService(db)
    return service.get_brand(brand_id)

@router.put("/{brand_id}", response_model=Brand)
async def update_brand(
    brand_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Re-scrape and update brand data.
    
    - **brand_id**: Unique identifier for the brand
    """
    service = BrandService(db)
    return service.update_brand(brand_id)

@router.delete("/{brand_id}")
async def delete_brand(brand_id: int, db: Session = Depends(get_db)):
    """
    Delete a brand and all its related data.
    
    - **brand_id**: Unique identifier for the brand
    """
    service = BrandService(db)
    service.delete_brand(brand_id)
    return {"message": "Brand deleted successfully"}

@router.get("/{brand_id}/products", response_model=List[dict])
async def get_brand_products(brand_id: int, db: Session = Depends(get_db)):
    """
    Get all products for a specific brand.
    
    - **brand_id**: Unique identifier for the brand
    """
    service = BrandService(db)
    brand = service.get_brand(brand_id)
    return [
        {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "image_url": product.image_url,
            "product_url": product.product_url,
            "availability": product.availability
        }
        for product in brand.products
    ]

@router.get("/{brand_id}/hero-products", response_model=List[dict])
async def get_brand_hero_products(brand_id: int, db: Session = Depends(get_db)):
    """
    Get hero products for a specific brand.
    
    - **brand_id**: Unique identifier for the brand
    """
    service = BrandService(db)
    brand = service.get_brand(brand_id)
    return [
        {
            "id": hero.id,
            "name": hero.name,
            "description": hero.description,
            "price": hero.price,
            "image_url": hero.image_url,
            "position": hero.position
        }
        for hero in brand.hero_products
    ]

@router.get("/{brand_id}/faqs", response_model=List[dict])
async def get_brand_faqs(brand_id: int, db: Session = Depends(get_db)):
    """
    Get FAQs for a specific brand.
    
    - **brand_id**: Unique identifier for the brand
    """
    service = BrandService(db)
    brand = service.get_brand(brand_id)
    return [
        {
            "id": faq.id,
            "question": faq.question,
            "answer": faq.answer,
            "category": faq.category
        }
        for faq in brand.faqs
    ]