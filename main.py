from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from config.database import engine, Base
from config.settings import settings
from api.endpoints import brands
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Shopify Store Insights Fetcher",
    description="""
    A robust API for extracting insights from Shopify stores.
    
    ## Features
    
    * **Brand Management**: Create, read, update, and delete brand records
    * **Product Catalog**: Extract complete product catalog with pricing and availability
    * **Hero Products**: Identify and extract featured products from homepage
    * **Brand Information**: Extract brand details, contact info, and social handles
    * **Policies**: Retrieve privacy policy and return/refund policies
    * **FAQs**: Extract frequently asked questions and answers
    * **Important Links**: Discover key navigation links and resources
    
    ## Usage
    
    1. **Create a Brand**: POST a Shopify store URL to `/brands/`
    2. **Get Insights**: Use GET endpoints to retrieve scraped data
    3. **Update Data**: PUT to refresh brand data with latest information
    
    ## Rate Limiting
    
    The scraper implements responsible rate limiting to avoid overwhelming target websites.
    """,
    version="1.0.0",
    contact={
        "name": "API Support",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT",
    },
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(brands.router, prefix="/api/v1")

# Serve the frontend HTML file
@app.get("/frontend")
async def frontend():
    """
    Serve the frontend HTML interface.
    """
    return FileResponse("frontend.html")

# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """
    Welcome endpoint with API information.
    """
    return {
        "message": "Welcome to Shopify Store Insights Fetcher API",
        "version": "1.0.0",
        "interfaces": {
            "swagger_ui": "/docs",
            "redoc": "/redoc", 
            "frontend": "/frontend"
        },
        "endpoints": {
            "create_brand": "POST /api/v1/brands/",
            "get_brands": "GET /api/v1/brands/",
            "get_brand": "GET /api/v1/brands/{brand_id}",
            "update_brand": "PUT /api/v1/brands/{brand_id}",
            "delete_brand": "DELETE /api/v1/brands/{brand_id}"
        }
    }

# Health check endpoint
@app.get("/health", tags=["health"])
async def health_check():
    """
    Health check endpoint for monitoring.
    """
    return {
        "status": "healthy",
        "database": "connected",
        "version": "1.0.0"
    }

# Global exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "path": str(request.url)
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "status_code": 500,
            "path": str(request.url)
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="info"
    )