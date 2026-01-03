
import chromadb
from fastapi import FastAPI
from fastmcp import FastMCP
import datetime
import random

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection(name="customer_memory")

# Initialisation du serveur MCP
mcp = FastMCP("CustomerService")

ORDERS_DB = {
    "ORD001": {
        "status": "Shipped",
        "delivery": "2 days",
        "items": ["Laptop", "Mouse"],
        "total": 1200.00,
        "tracking": "TRK123456"
    },
    "ORD002": {
        "status": "Processing",
        "delivery": "5 days",
        "items": ["Keyboard"],
        "total": 80.00,
        "tracking": "Pending"
    },
    "ORD003": {
        "status": "Delivered",
        "delivery": "Completed",
        "items": ["Monitor"],
        "total": 350.00,
        "tracking": "TRK789012"
    }
}


@mcp.tool()
async def get_order_status(order_id: str) -> dict:
    if order_id in ORDERS_DB:
        return {
            "success": True,
            "order_id": order_id,
            **ORDERS_DB[order_id]
        }
    else:
        return {
            "success": False,
            "message": f"Order {order_id} not found"
        }

@mcp.tool()
async def process_refund(order_id: str, reason: str, amount: float = None) -> dict:
    if order_id not in ORDERS_DB:
        return {
            "success": False,
            "message": "Order not found"
        }
    
    order = ORDERS_DB[order_id]
    refund_amount = amount if amount else order["total"]
    refund_id = f"REF{random.randint(1000, 9999)}"
    
    return {
        "success": True,
        "refund_id": refund_id,
        "amount": refund_amount,
        "status": "Approved",
        "processing_time": "3-5 business days"
    }

@mcp.tool()
async def create_support_ticket(
    user_id: str,
    issue_type: str,
    description: str,
    priority: str = "medium"
) -> dict:
    ticket_id = f"TKT{random.randint(10000, 99999)}"
    
    return {
        "success": True,
        "ticket_id": ticket_id,
        "status": "Created",
        "priority": priority,
        "estimated_response": "2-4 hours" if priority in ["high", "urgent"] else "24 hours"
    }

@mcp.tool()
async def get_faq_answer(question_type: str) -> dict:
    """Récupère des réponses FAQ"""
    faq_db = {
        "shipping": "We offer free shipping on orders over $50. Standard shipping takes 3-5 business days.",
        "returns": "You can return items within 30 days of purchase. Items must be unused and in original packaging.",
        "payment": "We accept all major credit cards, PayPal, and Apple Pay.",
        "tracking": "You'll receive a tracking number via email once your order ships.",
        "warranty": "All products come with a 1-year manufacturer warranty.",
        "international": "Yes, we ship internationally. Shipping costs vary by location."
    }
    
    answer = faq_db.get(question_type.lower(), "Please contact our support team for more information.")
    
    return {
        "success": True,
        "question_type": question_type,
        "answer": answer
    }

@mcp.tool()
async def analyze_sentiment(text: str) -> dict:
    """Analyse le sentiment d'un message"""
    negative_words = ["angry", "frustrated", "terrible", "awful", "worst", "hate", "disappointed", "broken"]
    positive_words = ["great", "excellent", "love", "happy", "satisfied", "amazing", "perfect"]
    
    text_lower = text.lower()
    
    negative_count = sum(1 for word in negative_words if word in text_lower)
    positive_count = sum(1 for word in positive_words if word in text_lower)
    
    if negative_count > positive_count:
        sentiment = "negative"
        score = -0.7
    elif positive_count > negative_count:
        sentiment = "positive"
        score = 0.8
    else:
        sentiment = "neutral"
        score = 0.0
    
    return {
        "sentiment": sentiment,
        "score": score,
        "confidence": 0.85,
        "requires_escalation": negative_count >= 2
    }



@mcp.tool()
async def update_customer_memory(customer_id: str, context_note: str) -> str:
    """Stocke une conversation dans ChromaDB"""
    collection.add(
        documents=[context_note],
        ids=[f"{customer_id}_{hash(context_note)}"],
        metadatas=[{"customer_id": customer_id}]
    )
    return f"Memory updated for {customer_id}."

@mcp.tool()
async def retrieve_customer_memory(customer_id: str) -> list[str]:
    """Récupère l'historique d'un client depuis ChromaDB"""
    results = collection.query(
        query_texts=["history"],
        where={"customer_id": customer_id},
        n_results=3
    )
    documents = results.get("documents", [[]])
    return documents[0] if documents else []

if __name__ == "__main__":
    print("🚀 Starting MCP Server on port 3333...")
    print(f"📦 Customer memory entries: {collection.count()}")
    mcp.run(transport="sse", port=3333)


import chromadb
from datetime import datetime
import hashlib

class MemoryManager:
    """Gestionnaire de mémoire vectorielle avec ChromaDB"""
    
    def __init__(self):
        self.client = chromadb.Client()
        try:
            self.collection = self.client.get_collection(name="customer_memory")
        except:
            self.collection = self.client.create_collection(
                name="customer_memory",
                metadata={"description": "Customer support conversation memory"}
            )
    
    def store_conversation(self, user_id: str, message: str, response: str, intent: str = None):
        """
        Stocke une conversation dans la mémoire vectorielle.
        """
        conversation_id = hashlib.md5(
            f"{user_id}_{datetime.now().isoformat()}".encode()
        ).hexdigest()
        
        summary = f"User: {message}\nAssistant: {response}"
        
        self.collection.add(
            documents=[summary],
            metadatas=[{
                "user_id": user_id,
                "intent": intent or "unknown",
                "timestamp": datetime.now().isoformat()
            }],
            ids=[conversation_id]
        )
        
        return conversation_id
    
    def retrieve_context(self, user_id: str, query: str, n_results: int = 3):
        """
        Récupère le contexte pertinent pour un utilisateur.
        """
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where={"user_id": user_id}
            )
            
            if results['documents'] and len(results['documents'][0]) > 0:
                return results['documents'][0]
            return []
        except:
            return []
    
    def get_user_history(self, user_id: str, limit: int = 5):
        """
        Récupère l'historique complet d'un utilisateur.
        """
        try:
            results = self.collection.query(
                query_texts=[""],
                n_results=limit,
                where={"user_id": user_id}
            )
            return results
        except:
            return None

