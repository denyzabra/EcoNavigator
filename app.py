"""
EcoNavigator Streamlit Web App

A beautiful web interface for the multi-agent carbon footprint assistant.

Usage:
    streamlit run app.py
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import uuid

from src.agents.coordinator import CoordinatorAgent
from src.memory.session_memory import SessionMemory
from src.memory.long_term_memory import LongTermMemory
from src.tools.co2_calculator import CO2Calculator
from src.tools.nutrition_api import NutritionTool
from src.tools.weather_api import WeatherTool

# Page config
st.set_page_config(
    page_title="EcoNavigator - Carbon Footprint Assistant",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #2E7D32;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #558B2F;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #F1F8E9;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #66BB6A;
    }
    .agent-badge {
        display: inline-block;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.8rem;
        font-weight: bold;
        margin: 0.2rem;
    }
    .agent-commute {
        background-color: #E3F2FD;
        color: #1976D2;
    }
    .agent-diet {
        background-color: #FFF3E0;
        color: #F57C00;
    }
    .agent-energy {
        background-color: #FFF9C4;
        color: #F9A825;
    }
    .agent-weather {
        background-color: #E0F2F1;
        color: #00897B;
    }
    .stButton>button {
        background-color: #66BB6A;
        color: white;
        border-radius: 0.5rem;
        border: none;
        padding: 0.5rem 1rem;
    }
    .stButton>button:hover {
        background-color: #4CAF50;
    }
    /* Make chat input larger and more visible */
    .stChatInput {
        font-size: 1rem;
    }
    .stChatInput > div {
        min-height: 60px;
    }
    .stChatInput textarea {
        min-height: 60px !important;
        font-size: 1rem !important;
    }
    /* Info box styling */
    .info-box {
        background-color: #E8F5E9;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #66BB6A;
        margin-bottom: 1rem;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
def init_session_state():
    """Initialize Streamlit session state."""
    if 'initialized' not in st.session_state:
        st.session_state.initialized = True
        st.session_state.user_id = f"web_user_{uuid.uuid4().hex[:8]}"
        st.session_state.session_id = f"session_{uuid.uuid4().hex[:8]}"
        st.session_state.messages = []
        st.session_state.total_queries = 0
        st.session_state.co2_saved = 0.0

        # Initialize agents and memory
        st.session_state.coordinator = CoordinatorAgent()
        st.session_state.session_memory = SessionMemory(
            session_id=st.session_state.session_id
        )
        st.session_state.long_term_memory = LongTermMemory(
            user_id=st.session_state.user_id
        )

        # Initialize tools for quick calculators
        st.session_state.co2_calc = CO2Calculator()
        st.session_state.nutrition_tool = NutritionTool()
        st.session_state.weather_tool = WeatherTool()


def render_header():
    """Render app header."""
    st.markdown('<div class="main-header">EcoNavigator</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Your AI-Powered Carbon Footprint Assistant</div>',
        unsafe_allow_html=True
    )


def render_sidebar():
    """Render sidebar with stats and options."""
    with st.sidebar:
        st.title("Dashboard")

        # User stats
        st.subheader("Your Stats")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Queries", st.session_state.total_queries)
        with col2:
            st.metric("CO₂ Saved", f"{st.session_state.co2_saved:.1f} kg")

        # Memory stats
        memory_stats = st.session_state.long_term_memory.get_stats()
        st.metric("Stored Facts", memory_stats['total_facts'])

        st.divider()

        # Agent status
        st.subheader("Available Agents")
        st.caption("AI specialists ready to help you")
        st.markdown("""
        <span class="agent-badge agent-commute">Commute</span>
        <span class="agent-badge agent-diet">Diet</span>
        <span class="agent-badge agent-energy">Energy</span>
        <span class="agent-badge agent-weather">Weather</span>
        """, unsafe_allow_html=True)
        st.caption("These agents work together to answer your questions")

        st.divider()

        # Actions
        if st.button("Clear Chat History"):
            st.session_state.messages = []
            st.session_state.session_memory.clear()
            st.rerun()

        if st.button("View Memory"):
            # Display stored memories
            st.subheader("Stored Memories")
            memory_stats = st.session_state.long_term_memory.get_stats()

            if memory_stats['total_facts'] > 0:
                st.write(f"**Total Facts Stored**: {memory_stats['total_facts']}")

                # Try to retrieve some facts
                context = st.session_state.long_term_memory.get_user_context("user preferences")
                if context != "No stored user context.":
                    st.text_area("Your Preferences", context, height=150, disabled=True)
                else:
                    st.info("No preferences stored yet. Chat with me to learn about your habits!")
            else:
                st.info("No memories stored yet. Start chatting to build your profile!")


def extract_and_store_preferences(user_input: str, response: dict):
    """
    Extract and store user preferences from conversation.

    Args:
        user_input: User's message
        response: Coordinator's response
    """
    lower_input = user_input.lower()

    # Transport preferences
    if "drive" in lower_input or "car" in lower_input:
        st.session_state.long_term_memory.store_fact(
            f"User mentioned driving/car usage on {datetime.now().date()}",
            category="commute"
        )

    if "bike" in lower_input or "bicycle" in lower_input or "cycling" in lower_input:
        st.session_state.long_term_memory.store_fact(
            "User is interested in cycling",
            category="commute"
        )

    # Dietary preferences
    if any(word in lower_input for word in ["vegetarian", "vegan", "plant-based"]):
        st.session_state.long_term_memory.store_fact(
            "User prefers plant-based diet",
            category="diet"
        )

    if "meat" in lower_input or "beef" in lower_input:
        st.session_state.long_term_memory.store_fact(
            f"User asked about meat/beef on {datetime.now().date()}",
            category="diet"
        )

    # Energy preferences
    if "solar" in lower_input or "renewable" in lower_input:
        st.session_state.long_term_memory.store_fact(
            "User interested in renewable energy",
            category="energy"
        )


def render_chat_interface():
    """Render main chat interface."""
    st.header("Chat with EcoNavigator")

    # Add helpful instructions
    if st.session_state.total_queries == 0:
        st.info("""
**Getting Started:**
Ask me questions about reducing your carbon footprint! I'll route your query to specialist agents who work together to help you.

**Try asking:**
• "What's the carbon footprint of eating 200g of beef?"
• "How can I reduce my commute emissions?"
• "What are energy-saving tips for my home?"

**Tip:** Use the **Calculators** tab above for quick CO2 calculations!
        """)

    # Chat history
    chat_container = st.container(height=400)
    with chat_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    # Chat input
    if prompt := st.chat_input("Ask me anything about reducing your carbon footprint..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})

        with chat_container:
            with st.chat_message("user"):
                st.markdown(prompt)

        # Process query
        with st.spinner("Thinking..."):
            context = {
                "user_id": st.session_state.user_id,
                "session_context": st.session_state.session_memory.get_context(limit=5),
                "user_context": st.session_state.long_term_memory.get_user_context(prompt),
                "location": None
            }

            response = st.session_state.coordinator.process_user_query(prompt, context)

            if "summary" in response:
                assistant_response = response["summary"]
            elif "error" in response:
                assistant_response = f"Sorry, I encountered an error: {response['error']}"
            else:
                assistant_response = "I'm not sure how to help with that. Can you rephrase?"

        # Add assistant message
        st.session_state.messages.append({"role": "assistant", "content": assistant_response})
        st.session_state.total_queries += 1

        with chat_container:
            with st.chat_message("assistant"):
                st.markdown(assistant_response)

        # Update memory
        st.session_state.session_memory.add_message("user", prompt)
        st.session_state.session_memory.add_message("assistant", assistant_response)

        # Extract and store user preferences
        extract_and_store_preferences(prompt, response)

        # Calculate CO2 savings from response
        if "insights" in response:
            for insight in response.get("insights", []):
                if "co2_kg" in insight:
                    st.session_state.co2_saved += insight.get("reduction_kg", 0)

        st.rerun()


def render_quick_calculators():
    """Render quick calculation tools."""
    st.header("Quick Calculators")
    st.info("Use these calculators to quickly estimate CO2 emissions from your daily activities. The results show your carbon footprint and suggest lower-carbon alternatives.")

    tab1, tab2, tab3 = st.tabs(["Commute", "Food", "Energy"])

    with tab1:
        st.subheader("Calculate Commute Emissions")
        col1, col2 = st.columns(2)

        with col1:
            distance = st.number_input("Distance (km)", min_value=0.0, value=10.0, step=0.5)
            vehicle_type = st.selectbox(
                "Vehicle Type",
                ["car_gasoline", "car_diesel", "car_electric", "bus", "train", "motorcycle", "bicycle", "walking"]
            )

        if st.button("Calculate Commute CO₂"):
            result = st.session_state.co2_calc.execute(
                activity="driving",
                distance_km=distance,
                vehicle_type=vehicle_type
            )

            if result.success:
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("CO₂ Emissions", result.data['co2_formatted'])
                with col2:
                    st.metric("Distance", f"{distance} km")
                with col3:
                    st.metric("Mode", vehicle_type.replace('_', ' ').title())

                # Store commute preference
                st.session_state.long_term_memory.store_fact(
                    f"User calculated {vehicle_type} emissions for {distance}km",
                    category="commute"
                )

                # Show comparison
                if 'alternatives' in result.data and result.data['alternatives']:
                    st.subheader("Lower-Carbon Alternatives")
                    current_co2 = result.data['co2_kg']

                    # Calculate potential savings and update CO2 saved
                    best_alternative = result.data['alternatives'][0] if result.data['alternatives'] else None
                    if best_alternative and current_co2 > best_alternative['co2_kg']:
                        potential_savings = current_co2 - best_alternative['co2_kg']
                        st.session_state.co2_saved += potential_savings
                        st.info(f"💡 **Potential Savings**: By switching to {best_alternative['vehicle'].replace('_', ' ').title()}, you could save {potential_savings:.2f} kg CO₂ per trip!")

                    for alt in result.data['alternatives'][:3]:
                        # Calculate reduction percentage
                        if current_co2 > 0:
                            reduction = ((current_co2 - alt['co2_kg']) / current_co2) * 100
                            reduction_text = f"saves {reduction:.0f}%" if reduction > 0 else "similar emissions"
                        else:
                            reduction_text = ""

                        mode_name = alt['vehicle'].replace('_', ' ').title()
                        if reduction > 0:
                            st.success(f"**{mode_name}**: {alt['co2_formatted']} ({reduction_text})")
                        else:
                            st.info(f"**{mode_name}**: {alt['co2_formatted']} ({reduction_text})")

                # Trigger rerun to update sidebar
                st.rerun()

    with tab2:
        st.subheader("Calculate Food Carbon Footprint")
        col1, col2 = st.columns(2)

        with col1:
            food_item = st.text_input("Food Item", "beef")
            quantity = st.number_input("Quantity (kg)", min_value=0.0, value=0.2, step=0.1)

        if st.button("Calculate Food CO₂"):
            result = st.session_state.nutrition_tool.execute(
                food_item=food_item,
                quantity=quantity,
                unit="kg",
                get_alternatives=True
            )

            if result.success:
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("CO₂ Emissions", result.data['co2_formatted'])
                with col2:
                    st.metric("Food", food_item.title())

                # Store food preference
                st.session_state.long_term_memory.store_fact(
                    f"User calculated carbon footprint for {food_item}",
                    category="diet"
                )

                # Show alternatives
                if 'alternatives' in result.data and result.data['alternatives']:
                    st.subheader("Plant-Based Alternatives")

                    # Add best alternative savings to CO2 saved
                    if result.data['alternatives']:
                        best_alt = result.data['alternatives'][0]
                        st.session_state.co2_saved += best_alt.get('reduction_kg', 0)

                    for alt in result.data['alternatives'][:3]:
                        st.success(f"**{alt['food_display']}**: {alt['co2_formatted']} (saves {alt['reduction_percent']}%)")

                # Trigger rerun to update sidebar
                st.rerun()

    with tab3:
        st.subheader("Calculate Energy Emissions")
        col1, col2 = st.columns(2)

        with col1:
            monthly_kwh = st.number_input("Monthly Usage (kWh)", min_value=0.0, value=350.0, step=10.0)
            region = st.selectbox("Region", ["US", "EU", "CN", "IN", "BR", "ZA", "AU"])

        if st.button("Calculate Energy CO₂"):
            result = st.session_state.co2_calc.execute(
                activity="electricity",
                kwh=monthly_kwh,
                region=region
            )

            if result.success:
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Monthly CO₂", result.data['co2_formatted'])
                with col2:
                    st.metric("Usage", f"{monthly_kwh} kWh")
                with col3:
                    st.metric("Region", region)

                # Store energy usage preference
                st.session_state.long_term_memory.store_fact(
                    f"User calculated energy emissions for {monthly_kwh} kWh/month in {region}",
                    category="energy"
                )

                # Show tips
                st.subheader("Energy Saving Tips")
                st.info("**LED Lighting**: Replace incandescent bulbs with LEDs (75% energy savings)")
                st.info("**Smart Thermostat**: Optimize heating/cooling (10-15% savings)")
                st.info("**Energy Star Appliances**: Upgrade old appliances (20-30% savings)")

                # Trigger rerun to update sidebar
                st.rerun()


def render_analytics():
    """Render analytics dashboard."""
    st.header("Carbon Impact Analytics")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Queries", st.session_state.total_queries, delta=None)

    with col2:
        st.metric("Session Time", "Just started" if st.session_state.total_queries == 0 else f"{st.session_state.total_queries} interactions")

    with col3:
        memory_stats = st.session_state.long_term_memory.get_stats()
        st.metric("Preferences Learned", memory_stats['total_facts'])

    st.divider()

    # Carbon impact visualization
    st.subheader("Your Carbon Journey")

    if st.session_state.co2_saved > 0:
        # Show total impact
        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Total Potential Savings",
                f"{st.session_state.co2_saved:.2f} kg CO₂",
                help="Cumulative CO₂ savings discovered through calculators and recommendations"
            )

        with col2:
            # Convert to tree equivalents (1 tree absorbs ~21 kg CO2/year)
            tree_equivalent = st.session_state.co2_saved / 21
            st.metric(
                "Tree Equivalent",
                f"{tree_equivalent:.2f} trees/year",
                help="Number of trees needed to absorb this amount of CO₂ annually"
            )

        # Create simple bar chart showing impact
        st.subheader("Environmental Impact")

        categories = ["Your Savings", "Average Daily US Person*", "Target (Paris Agreement)"]
        values = [st.session_state.co2_saved, 44.0, 2.3]
        colors = ["#66BB6A", "#FFA726", "#42A5F5"]

        fig = go.Figure(data=[
            go.Bar(
                x=categories,
                y=values,
                marker_color=colors,
                text=[f"{v:.2f} kg" for v in values],
                textposition='auto',
            )
        ])

        fig.update_layout(
            title="Your Carbon Savings vs. Benchmarks",
            xaxis_title="Category",
            yaxis_title="CO₂ (kg)",
            showlegend=False,
            height=400
        )

        st.plotly_chart(fig, width="stretch")

        st.caption("*Average US person: ~44 kg CO₂/day | Paris Agreement target: ~2.3 kg CO₂/day")

        # Show recommendations
        st.subheader("Keep Going!")
        col1, col2, col3 = st.columns(3)

        with col1:
            st.info("**Next Steps**\nExplore more categories in the Calculators tab")

        with col2:
            st.success("**Share Your Impact**\nInspire others to reduce their footprint")

        with col3:
            st.warning("**Track Progress**\nUse the Chat to get personalized tips")

    else:
        # No data yet - show getting started message
        st.info("""
**Start Your Carbon Journey!**

Use the **Calculators** tab or **Chat** with EcoNavigator to discover ways to reduce your carbon footprint.

Every calculation shows you potential savings - your total impact will appear here as you explore!
        """)

        # Show example categories
        st.subheader("Categories to Explore")
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("🚗 **Commute**")
            st.caption("Transportation emissions")

        with col2:
            st.markdown("🍽️ **Diet**")
            st.caption("Food carbon footprint")

        with col3:
            st.markdown("⚡ **Energy**")
            st.caption("Home electricity usage")


def main():
    """Main app entry point."""
    init_session_state()
    render_header()
    render_sidebar()

    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["Chat", "Calculators", "Analytics"])

    with tab1:
        render_chat_interface()

    with tab2:
        render_quick_calculators()

    with tab3:
        render_analytics()

    # Footer
    st.divider()
    st.markdown("""
    <div style='text-align: center; color: #666; padding: 1rem;'>
        EcoNavigator - Built for a sustainable future |
        Powered by Google Gemini 2.5 & Multi-Agent AI
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
