import html
from urllib.parse import quote
import streamlit as st
import pandas as pd
from watched import getMovieList, getProfile, getReviews, DataError
from datavis import decades, ratingDistribution, moviesPerYear, moviesPerMonth
import game

st.set_page_config(layout="wide")
if "selected_view" not in st.session_state:
    st.session_state.selected_view = None
if "game" not in st.session_state:
    st.session_state.game = None   # set while the review game is being played

# Each visitor picks light or dark in Streamlit's own Settings menu (night by default,
# from .streamlit/config.toml). The charts read that visitor's choice so their colors match.
theme = st.context.theme.type or "dark"

MAX_FILE_MB = 10    # per file; a 10,000-film watched.csv is under 1 MB
MAX_TOTAL_MB = 50   # whole folder
LETTERBOXD_GREEN = "#00ac1c"  # keep in step with primaryColor in .streamlit/config.toml

def onUpload():
    """New upload: fold the file list away and open the first chart.
    Cleared upload: reopen the box for the next one. Either way, a game in progress ends."""
    st.session_state.game = None
    if st.session_state.uploader:
        st.session_state.upload_box = False
        st.session_state.selected_view = "Decades Breakdown"
    else:
        st.session_state.upload_box = True
        st.session_state.selected_view = None

if "upload_box" not in st.session_state:
    st.session_state.upload_box = True   # open until something is uploaded

# Round "?" laid over the right end of the upload box's header; its tooltip explains how to
# get the export. Streamlit can't put a button in an expander header, so CSS positions it.
st.html("""<style>
    .st-key-data_box { position: relative; }
    .st-key-download_help { position: absolute; top: 7px; right: 12px; width: auto; z-index: 1; }
    .st-key-download_help button {
        width: 26px; height: 26px; min-height: 0; padding: 0; border-radius: 50%;
    }
</style>""")
dataBox = st.container(key="data_box")
with dataBox:
    st.button("?", key="download_help",
              help="**Download data:** Sign in to Letterboxd → Settings → Data → Export your data → "
                   "Unzip the file → Upload the folder")

with dataBox, st.expander("📁 Letterboxd data", key="upload_box", on_change="rerun"):
    st.link_button("Open Letterboxd data settings", "https://letterboxd.com/settings/data/",
                   icon=":material/open_in_new:")
    fileUploaded = st.file_uploader("Upload your Letterboxd export folder (unzip the export first)",
                                    type = ["csv"], accept_multiple_files="directory",
                                    max_upload_size=MAX_FILE_MB, key="uploader", on_change=onUpload)
    st.caption("Your files are read in memory to draw the charts and aren't saved. "
               "They're sent to the server this app runs on, and the game looks up "
               "film titles on The Movie Database (TMDB) for posters.")

movieList = None
profile = None
reviews = []
if fileUploaded:
    totalMB = sum(f.size for f in fileUploaded) / (1024 * 1024)
    if totalMB > MAX_TOTAL_MB:
        st.error(f"That folder is {totalMB:.0f} MB. The limit is {MAX_TOTAL_MB} MB; "
                 "make sure you picked the Letterboxd export folder.")
    else:
        try:
            movieList = getMovieList(fileUploaded)
            profile = getProfile(fileUploaded)
            reviews = getReviews(fileUploaded)
        except DataError as e:
            st.error(str(e))

if movieList is not None:
    visualizations = {
        "Decades Breakdown": lambda theme: decades(movieList, theme),
        "Rating Distribution": lambda theme: ratingDistribution(movieList, theme),
        "Movies Per Year": lambda theme: moviesPerYear(movieList, theme),
        "Movies Per Month": lambda theme: moviesPerMonth(movieList, theme),
    }
    st.subheader("Choose what you  wish to see")
    labels = list(visualizations.keys())
    BUTTON_WIDTH = 180  # px; every view button is the same size

    # View buttons in a row on the left, Letterboxd Wrapped (the game) on its own at the right
    viewCol, playCol = st.columns([4, 1], vertical_alignment="center")
    with viewCol:
        with st.container(horizontal=True):
            for i, label in enumerate(labels):
                if st.button(label, width=BUTTON_WIDTH, key=f"view_{i}"):
                    st.session_state.selected_view = label
                    game.stop()   # picking a chart leaves the game
    with playCol:
        with st.container(horizontal=True, horizontal_alignment="right"):
            playable = game.canPlay(reviews, movieList)
            st.button("Letterboxd Wrapped", width=200, key="play", type="primary",  # wider: longer label
                      disabled=not playable, on_click=game.start, args=(reviews, movieList),
                      help=None if playable else
                      "Guess the film from your review. Needs reviews.csv with at least one review.")

    # Account: a round initial stands in for the picture, which the export doesn't include
    if profile is not None:
        initial = html.escape(profile.displayName[:1].upper())
        name = html.escape(profile.displayName)
        username = html.escape(profile.username)
        profileUrl = f"https://letterboxd.com/{quote(profile.username)}/"
        st.html(f"""
            <div style="display:flex;align-items:center;gap:12px;margin-top:4px;">
                <div style="width:48px;height:48px;border-radius:50%;background:{LETTERBOXD_GREEN};
                            color:#ffffff;display:flex;align-items:center;justify-content:center;
                            font-size:22px;font-weight:600;flex-shrink:0;">{initial}</div>
                <div style="line-height:1.3;">
                    <div style="font-weight:600;font-size:16px;">{name}</div>
                    <a href="{profileUrl}" target="_blank" rel="noopener"
                       style="font-size:14px;opacity:0.75;color:inherit;">@{username}</a>
                </div>
            </div>""")

    # Green border on the chosen button (styled after the loop, so it reflects this click)
    if st.session_state.game is None and st.session_state.selected_view in labels:
        chosen = labels.index(st.session_state.selected_view)
        st.html(f"""<style>
            .st-key-view_{chosen} button {{
                border: 2px solid {LETTERBOXD_GREEN};
            }}
        </style>""")

    st.divider()

    if st.session_state.game is not None:
        game.show(reviews, movieList)
    elif st.session_state.selected_view:
        st.subheader(st.session_state.selected_view)
        chart, caption = visualizations[st.session_state.selected_view](theme)
        if caption:
            st.caption(caption)
        st.altair_chart(chart, width="stretch")