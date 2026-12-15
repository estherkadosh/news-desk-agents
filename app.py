"""Optional Streamlit interface."""

import streamlit as st
import streamlit.components.v1 as components

from main import OUTPUT_FILE, NewsFlow

st.set_page_config(page_title="News Desk", layout="wide")
st.title("News Desk")
st.caption("Generate today's Hebrew news page with four AI agents.")

if st.button("Create today's news page"):
    with st.spinner("Researching, writing, reviewing and publishing..."):
        try:
            NewsFlow().kickoff()
            st.success("Done!")
        except Exception as exc:
            st.error(f"News generation failed: {exc}")

if OUTPUT_FILE.exists():
    html = OUTPUT_FILE.read_text(encoding="utf-8")
    components.html(html, height=900, scrolling=True)
    st.download_button("Download HTML", data=html, file_name="news_page.html", mime="text/html")
