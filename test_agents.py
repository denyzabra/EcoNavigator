"""
Quick test script to verify agents and coordinator work correctly.
"""

import sys
from src.agents.coordinator import CoordinatorAgent
from src.memory.session_memory import SessionMemory
from src.memory.long_term_memory import LongTermMemory

def test_beef_query():
    """Test the beef carbon footprint query."""
    print("="*60)
    print("Testing EcoNavigator with Gemini 3.0")
    print("="*60)

    # Initialize components
    print("\n1. Initializing components...")
    try:
        coordinator = CoordinatorAgent()
        session_memory = SessionMemory(session_id="test_session")
        long_term_memory = LongTermMemory(user_id="test_user")
        print("   ✅ All components initialized successfully")
    except Exception as e:
        print(f"   ❌ Initialization failed: {e}")
        return False

    # Test query
    print("\n2. Testing query: 'What is the carbon footprint of eating 200g of beef?'")
    query = "What is the carbon footprint of eating 200g of beef?"

    context = {
        "user_id": "test_user",
        "session_context": "",
        "user_context": "No stored user context.",
        "food_item": "beef",
        "quantity": 0.2,  # 200g = 0.2kg
        "unit": "kg"
    }

    try:
        print("   🤔 Processing query...")
        response = coordinator.process_user_query(query, context)

        if "summary" in response:
            print("\n3. Response received:")
            print("-"*60)
            print(response["summary"])
            print("-"*60)
            print("\n   ✅ Test PASSED - Agent system working correctly!")
            print(f"\n   Agents consulted: {', '.join(response.get('agents_consulted', []))}")
            return True
        else:
            print(f"   ❌ No summary in response: {response}")
            return False

    except Exception as e:
        print(f"   ❌ Query processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_beef_query()
    sys.exit(0 if success else 1)
