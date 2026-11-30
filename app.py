import streamlit as st
import base64
import json
import os
from openai import OpenAI
from duckduckgo_search import DDGS

client = OpenAI()

def encode_image(uploaded_file):
    return base64.b64encode(uploaded_file.getvalue()).decode('utf-8')

# --- UI Setup ---
st.set_page_config(page_title="AI Punch List Assistant", page_icon="🚧")
st.title("🚧 AI Punch List Assistant")
st.write("Upload a punch list photo to get a clean summary and a visual reference.")

# --- Inputs ---
uploaded_file = st.file_uploader("1. Upload Punch List Photo", type=["jpg", "jpeg", "png"])
owner_notes = st.text_area("2. Owner Notes", placeholder="Paste the jumbled notes here...")
target_language = st.selectbox("3. Target Language for Laborer", ["Spanish", "Portuguese", "Polish", "French", "English"])

# --- Processing logic ---
if st.button("Generate Punch Instructions"):
    if uploaded_file and owner_notes:
        with st.spinner("Analyzing defect, translating, and finding reference images..."):
            try:
                base64_image = encode_image(uploaded_file)
                
                # 1. Ask GPT to output JSON and generate a specific search query
                system_prompt = f"""
                You are a master superintendent. Look at the image and the notes: "{owner_notes}".
                
                You MUST respond in valid JSON format using exactly these four keys:
                "issue": "1-sentence summary of the defect",
                "action": "2-3 bullet points on how to fix it properly (in English)",
                "translation": "The exact same summary and action steps translated into {target_language}",
                "search_query": "A 3-6 word search query to find a photo showing the 'correct way' or 'best practice' for this specific construction element."
                """
                
                response = client.chat.completions.create(
                    model="gpt-4o",
                    response_format={ "type": "json_object" },
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": system_prompt},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                            ]
                        }
                    ],
                    max_tokens=600
                )
                
                # 2. Parse the JSON returned by GPT-4o
                result_data = json.loads(response.choices[0].message.content)
                
                # 3. Use DuckDuckGo to find a reference image based on GPT's query
                st.success("Analysis Complete!")
                st.markdown(f"### 🛠️ Required Fix ({target_language})")
                st.write(result_data["translation"])
                
                st.markdown("### 📸 Reference: The Correct Way")
                st.write(f"*Searching web for: '{result_data['search_query']}'*")
                
                # Search for the image
                search_results = DDGS().images(result_data["search_query"], max_results=1)
                
                if search_results:
                    ref_image_url = search_results[0]['image']
                    st.image(ref_image_url, caption="Best practice reference from the web")
                else:
                    st.info("No visual reference found for this specific issue.")
                    
            except Exception as e:
                st.error(f"An error occurred: {e}")
    else:
        st.warning("Please upload a photo and add notes first.")