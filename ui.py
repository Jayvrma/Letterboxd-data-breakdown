import streamlit as st
from streamlit import config as st_config
import pandas as pd
from watched import getMovieList, DataError
from datavis import decades, ratingDistribution, moviesPerYear

st.set_page_config(layout="wide")
if "selected_view" not in st.session_state:
    st.session_state.selected_view = None

# Day/night switch, night by default. Streamlit has no public way to change theme from
# Python, so this sets the theme config option and reruns; the theme config is re-sent
# to the browser on every run. (The option is app-wide: other open tabs follow on rerun.)
_, switchCol = st.columns([5, 1])
with switchCol:
    nightMode = st.toggle("🌙", value=True, key="night_mode", help="Night mode")
theme = "dark" if nightMode else "light"
if st_config.get_option("theme.base") != theme:
    st_config.set_option("theme.base", theme)
    st.rerun()

MAX_FILE_MB = 10    # per file; a 10,000-film watched.csv is under 1 MB
MAX_TOTAL_MB = 50   # whole folder
LETTERBOXD_GREEN = "#00ac1c"  # keep in step with primaryColor in .streamlit/config.toml

def onUpload():
    """New upload: fold the file list away and open the first chart.
    Cleared upload: reopen the box for the next one."""
    if st.session_state.uploader:
        st.session_state.upload_box = False
        st.session_state.selected_view = "Decades Breakdown"
    else:
        st.session_state.upload_box = True
        st.session_state.selected_view = None

if "upload_box" not in st.session_state:
    st.session_state.upload_box = True   # open until something is uploaded

with st.expander("📁 Letterboxd data", key="upload_box", on_change="rerun"):
    fileUploaded = st.file_uploader("Upload your Letterboxd export folder (unzip the export first)",
                                    type = ["csv"], accept_multiple_files="directory",
                                    max_upload_size=MAX_FILE_MB, key="uploader", on_change=onUpload)

movieList = None
if fileUploaded:
    totalMB = sum(f.size for f in fileUploaded) / (1024 * 1024)
    if totalMB > MAX_TOTAL_MB:
        st.error(f"That folder is {totalMB:.0f} MB. The limit is {MAX_TOTAL_MB} MB; "
                 "make sure you picked the Letterboxd export folder.")
    else:
        try:
            movieList = getMovieList(fileUploaded)
        except DataError as e:
            st.error(str(e))

if movieList is not None:
    visualizations = {
        "Decades Breakdown": lambda theme: decades(movieList, theme),
        "Rating Distribution": lambda theme: ratingDistribution(movieList, theme),
        "Movies Per Year": lambda theme: moviesPerYear(movieList, theme),
    }
    st.subheader("Choose what you  wish to see")
    cols = st.columns(3)
    labels = list(visualizations.keys())

    for i, label in enumerate(labels):
        col = cols[i % 3]
        with col:
            if st.button(label, width="stretch", key=f"view_{i}"):
                st.session_state.selected_view = label

    # Green border on the chosen button (styled after the loop, so it reflects this click)
    if st.session_state.selected_view in labels:
        chosen = labels.index(st.session_state.selected_view)
        st.html(f"""<style>
            .st-key-view_{chosen} button {{
                border: 2px solid {LETTERBOXD_GREEN};
            }}
        </style>""")

    st.divider()

    if st.session_state.selected_view:
        st.subheader(st.session_state.selected_view)
        chart, caption = visualizations[st.session_state.selected_view](theme)
        if caption:
            st.caption(caption)
        st.altair_chart(chart, width="stretch")