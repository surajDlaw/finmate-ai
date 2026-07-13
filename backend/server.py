from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
from bson import ObjectId
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET', 'finmate-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 10080  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security
security = HTTPBearer()

# LLM Configuration
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============= Models =============

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class ExpenseCreate(BaseModel):
    amount: float
    description: str
    category: Optional[str] = None
    date: Optional[str] = None  # ISO format date string

class ExpenseUpdate(BaseModel):
    amount: Optional[float] = None
    description: Optional[str] = None
    category: Optional[str] = None
    date: Optional[str] = None

class ExpenseResponse(BaseModel):
    id: str
    amount: float
    description: str
    category: str
    date: str
    user_id: str
    created_at: str

# ============= Helper Functions =============

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

async def categorize_expense_with_ai(description: str) -> str:
    """Use AI to categorize expense based on description"""
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"expense-categorization-{datetime.utcnow().timestamp()}",
            system_message="You are an expense categorization assistant. Categorize expenses into one of these categories: Food, Transport, Shopping, Bills, Entertainment, Health, Education, Others. Respond with ONLY the category name, nothing else."
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=f"Categorize this expense: {description}")
        response = await chat.send_message(user_message)
        
        # Clean up the response
        category = response.strip()
        valid_categories = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Education", "Others"]
        
        # Check if response is one of valid categories
        if category in valid_categories:
            return category
        else:
            # Default to Others if AI returns something unexpected
            return "Others"
    except Exception as e:
        logger.error(f"AI categorization failed: {str(e)}")
        return "Others"

# ============= Auth Routes =============

@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    user_doc = {
        "email": user_data.email,
        "password": hashed_password,
        "name": user_data.name,
        "created_at": datetime.utcnow().isoformat()
    }
    
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    # Create access token
    access_token = create_access_token(data={"sub": user_id})
    
    user_response = UserResponse(
        id=user_id,
        email=user_data.email,
        name=user_data.name
    )
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@api_router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    # Find user
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    # Create access token
    user_id = str(user["_id"])
    access_token = create_access_token(data={"sub": user_id})
    
    user_response = UserResponse(
        id=user_id,
        email=user["email"],
        name=user["name"]
    )
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        name=current_user["name"]
    )

# ============= Expense Routes =============

@api_router.post("/expenses", response_model=ExpenseResponse)
async def create_expense(expense: ExpenseCreate, current_user: dict = Depends(get_current_user)):
    # Auto-categorize if category not provided
    category = expense.category
    if not category:
        category = await categorize_expense_with_ai(expense.description)
    
    # Use current date if not provided
    expense_date = expense.date if expense.date else datetime.utcnow().isoformat()
    
    expense_doc = {
        "amount": expense.amount,
        "description": expense.description,
        "category": category,
        "date": expense_date,
        "user_id": str(current_user["_id"]),
        "created_at": datetime.utcnow().isoformat()
    }
    
    result = await db.expenses.insert_one(expense_doc)
    expense_doc["id"] = str(result.inserted_id)
    
    return ExpenseResponse(
        id=str(result.inserted_id),
        amount=expense.amount,
        description=expense.description,
        category=category,
        date=expense_date,
        user_id=str(current_user["_id"]),
        created_at=expense_doc["created_at"]
    )

@api_router.get("/expenses", response_model=List[ExpenseResponse])
async def get_expenses(current_user: dict = Depends(get_current_user)):
    expenses = await db.expenses.find({"user_id": str(current_user["_id"])}).sort("date", -1).to_list(1000)
    
    return [
        ExpenseResponse(
            id=str(expense["_id"]),
            amount=expense["amount"],
            description=expense["description"],
            category=expense["category"],
            date=expense["date"],
            user_id=expense["user_id"],
            created_at=expense["created_at"]
        )
        for expense in expenses
    ]

@api_router.get("/expenses/{expense_id}", response_model=ExpenseResponse)
async def get_expense(expense_id: str, current_user: dict = Depends(get_current_user)):
    try:
        expense = await db.expenses.find_one({"_id": ObjectId(expense_id), "user_id": str(current_user["_id"])})
        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        return ExpenseResponse(
            id=str(expense["_id"]),
            amount=expense["amount"],
            description=expense["description"],
            category=expense["category"],
            date=expense["date"],
            user_id=expense["user_id"],
            created_at=expense["created_at"]
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.put("/expenses/{expense_id}", response_model=ExpenseResponse)
async def update_expense(expense_id: str, expense_update: ExpenseUpdate, current_user: dict = Depends(get_current_user)):
    try:
        # Find expense
        expense = await db.expenses.find_one({"_id": ObjectId(expense_id), "user_id": str(current_user["_id"])})
        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        # Prepare update data
        update_data = {}
        if expense_update.amount is not None:
            update_data["amount"] = expense_update.amount
        if expense_update.description is not None:
            update_data["description"] = expense_update.description
        if expense_update.category is not None:
            update_data["category"] = expense_update.category
        if expense_update.date is not None:
            update_data["date"] = expense_update.date
        
        # Update expense
        await db.expenses.update_one({"_id": ObjectId(expense_id)}, {"$set": update_data})
        
        # Get updated expense
        updated_expense = await db.expenses.find_one({"_id": ObjectId(expense_id)})
        
        return ExpenseResponse(
            id=str(updated_expense["_id"]),
            amount=updated_expense["amount"],
            description=updated_expense["description"],
            category=updated_expense["category"],
            date=updated_expense["date"],
            user_id=updated_expense["user_id"],
            created_at=updated_expense["created_at"]
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.delete("/expenses/{expense_id}")
async def delete_expense(expense_id: str, current_user: dict = Depends(get_current_user)):
    try:
        result = await db.expenses.delete_one({"_id": ObjectId(expense_id), "user_id": str(current_user["_id"])})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        return {"message": "Expense deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.get("/expenses/stats/monthly")
async def get_monthly_stats(current_user: dict = Depends(get_current_user)):
    """Get monthly expense statistics"""
    # Get current month's expenses
    now = datetime.utcnow()
    start_of_month = datetime(now.year, now.month, 1).isoformat()
    
    expenses = await db.expenses.find({"user_id": str(current_user["_id"])}).to_list(1000)
    
    # Filter current month
    current_month_expenses = [
        exp for exp in expenses 
        if exp["date"] >= start_of_month
    ]
    
    # Calculate total
    total = sum(exp["amount"] for exp in current_month_expenses)
    
    # Category breakdown
    category_totals = {}
    for exp in current_month_expenses:
        cat = exp["category"]
        category_totals[cat] = category_totals.get(cat, 0) + exp["amount"]
    
    return {
        "total": total,
        "count": len(current_month_expenses),
        "categories": category_totals,
        "month": now.strftime("%B %Y")
    }

# Health check
@api_router.get("/")
async def root():
    return {"message": "FinMate AI API", "status": "running"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
