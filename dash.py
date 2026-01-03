import streamlit as st
import requests
import json
from datetime import datetime

st.set_page_config(
    page_title="AI Customer Support",
    page_icon="🤖",
    layout="wide"
)

if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'user_id' not in st.session_state:
    st.session_state.user_id = f"USER{hash(datetime.now()) % 10000}"

st.title("🤖 AI Customer Support System")
st.markdown("---")

with st.sidebar:
    st.header("📊 System Info")
    st.info(f"**User ID:** {st.session_state.user_id}")
    st.info(f"**Session:** {len(st.session_state.messages)} messages")
    
    st.markdown("---")
    st.header("🔧 Quick Actions")
    
    if st.button("🔍 Track Order"):
        st.session_state.messages.append({
            "role": "user",
            "content": "I want to track my order ORD001"
        })
        st.rerun()
    
    if st.button("💰 Request Refund"):
        st.session_state.messages.append({
            "role": "user",
            "content": "I need a refund for order ORD002"
        })
        st.rerun()
    
    if st.button("❓ View FAQ"):
        st.session_state.messages.append({
            "role": "user",
            "content": "What is your shipping policy?"
        })
        st.rerun()
    
    st.markdown("---")
    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()

# Zone de chat
st.subheader("💬 Chat with Support Assistant")

# Afficher l'historique des messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input utilisateur
user_input = st.chat_input("How can we help you today?")

if user_input:
    # Ajouter le message utilisateur
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })
    
    # Afficher le message utilisateur
    with st.chat_message("user"):
        st.markdown(user_input)
    
    # Appeler n8n webhook
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = requests.post(
                    "http://localhost:5678/webhook/customer",
                    json={
                        "message": user_input,
                        "user_id": st.session_state.user_id
                    },
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    reply = result.get("reply", "I apologize, but I couldn't process your request.")
                    
                    st.markdown(reply)
                    
                    # Afficher les informations supplémentaires si disponibles
                    if "intent" in result:
                        st.caption(f"🎯 Intent: {result['intent']}")
                    if "confidence" in result:
                        st.caption(f"📊 Confidence: {result['confidence']}")
                    
                    # Ajouter la réponse à l'historique
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": reply
                    })
                else:
                    st.error(f"Error: Unable to connect to support system (Status: {response.status_code})")
                    
            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to n8n. Make sure n8n is running on http://localhost:5678")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

# Footer
st.markdown("---")
st.caption("Powered by n8n, Ollama, MCP, and ChromaDB | Multi-Agent AI System")
