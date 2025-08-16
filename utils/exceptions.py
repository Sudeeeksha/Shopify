from fastapi import HTTPException

class BrandNotFoundError(HTTPException):
    def __init__(self, message: str):
        super().__init__(status_code=404, detail=message)

class ScrapingError(HTTPException):
    def __init__(self, message: str):
        super().__init__(status_code=500, detail=message)

class ValidationError(HTTPException):
    def __init__(self, message: str):
        super().__init__(status_code=422, detail=message)