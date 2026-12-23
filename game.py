"""Guess the film. Two kinds of question take turns:
review: one of the user's reviews, and three films to pick the one it's about;
rating: a star rating, and three films with different ratings to pick the one rated that."""
import html
import random
import re
import streamlit as st
from posters import posterUrl

GREEN = "#00ac1c"  # Letterboxd green, as in ui.py
RED = "#e5484d"
OPTION_COUNT = 3
POSTER_WIDTH = 200  # px; posters are 2:3, so each card is 300px tall


def canPlay(reviews, movieList):
    """Enough to play: at least one review and three different films to choose between."""
    return bool(reviews) and len(_filmPool(reviews, movieList)) >= OPTION_COUNT


def _filmPool(reviews, movieList):
    """Every film the user has logged or reviewed, as (name, year), with no repeats."""
    films = {(m.name, m.year) for m in movieList}
    films.update((r.name, r.year) for r in reviews)
    return sorted(films)


def _ratedFilms(movieList):
    """{(name, year): rating} for every film the user rated."""
    return {(m.name, m.year): m.rating for m in movieList if m.rating}


def _canAskRatings(movieList):
    """Rating questions need three films that all have different ratings."""
    return len(set(_ratedFilms(movieList).values())) >= OPTION_COUNT


def _setOptions(game, answer, others):
    options = others + [answer]
    random.shuffle(options)
    game['options'] = options
    game['answer'] = options.index(answer)
    game['picked'] = None


def _newReviewRound(game, reviews, movieList, reviewIndex):
    """The reviewed film plus two others from the user's films."""
    review = reviews[reviewIndex]
    answer = (review.name, review.year)
    others = [f for f in _filmPool(reviews, movieList) if f != answer]
    game['review'] = reviewIndex
    _setOptions(game, answer, random.sample(others, OPTION_COUNT - 1))


def _newRatingRound(game, movieList):
    """A rated film plus two films whose ratings differ from it and from each other,
    so only one choice can be right. Films already asked about are used last."""
    rated = _ratedFilms(movieList)
    fresh = [f for f in rated if f not in game['ratingAsked']] or list(rated)
    answer = random.choice(fresh)
    game['ratingAsked'].add(answer)
    target = rated[answer]
    otherRatings = random.sample(sorted({r for r in rated.values() if r != target}), OPTION_COUNT - 1)
    others = [random.choice([f for f, r in rated.items() if r == rating]) for rating in otherRatings]
    game['rating'] = target
    _setOptions(game, answer, others)


def _newRound(game, reviews, movieList):
    kind, reviewIndex = game['rounds'][game['pos']]
    game['kind'] = kind
    if kind == 'review':
        _newReviewRound(game, reviews, movieList, reviewIndex)
    else:
        _newRatingRound(game, movieList)


def start(reviews, movieList):
    """Every review once, in random order, with a rating question after each one but the last."""
    order = list(range(len(reviews)))
    random.shuffle(order)
    rounds = []
    for n, i in enumerate(order):
        rounds.append(('review', i))
        if n < len(order) - 1 and _canAskRatings(movieList):
            rounds.append(('rating', None))
    game = {'rounds': rounds, 'reviewCount': len(reviews), 'pos': 0, 'score': 0, 'ratingAsked': set()}
    _newRound(game, reviews, movieList)
    st.session_state.game = game


def stop():
    st.session_state.game = None


def _pick(i):
    game = st.session_state.game
    if game['picked'] is None:
        game['picked'] = i
        if i == game['answer']:
            game['score'] += 1


def _next(reviews, movieList):
    game = st.session_state.game
    game['pos'] += 1
    if game['pos'] < len(game['rounds']):
        _newRound(game, reviews, movieList)


def _hideTitle(text, name):
    """Blank out the film's title where the review names it. Titles under four letters
    (like "It") are left alone, or every matching word in the review would be blanked."""
    if len(name) < 4:
        return text
    return re.sub(rf'\b{re.escape(name)}\b', '▇▇▇▇', text, flags=re.IGNORECASE)


def _label(film):
    name, year = film
    return f"{name} ({year})"


def _posterStyles(game):
    """CSS that turns each choice button into a poster card with the film's name over the bottom.
    After a pick: the right film gets a green frame, a wrong pick a red one, the rest grey out."""
    answered = game['picked'] is not None
    css = []
    for i, (name, year) in enumerate(game['options']):
        url = posterUrl(name, year)   # None: no key, not found, or TMDB unreachable
        shade = "linear-gradient(to bottom, rgba(0,0,0,0) 50%, rgba(0,0,0,0.9) 100%)"
        picture = f"{shade}, url('{url}') center / cover no-repeat" if url else \
            f"{shade}, #2c3440"   # plain card in Letterboxd's slate
        frame, look = "transparent", ""
        if answered:
            if i == game['answer']:
                frame = GREEN
            elif i == game['picked']:
                frame = RED
            else:
                look = "filter: grayscale(1); opacity: 0.35 !important;"
        css.append(f"""
            .st-key-game_opt_{i} button {{
                background: {picture} !important;
                aspect-ratio: 2 / 3; height: auto;
                display: flex; align-items: flex-end; justify-content: center;
                padding: 12px 10px; border-radius: 8px;
                border: 4px solid {frame} !important;
                color: #ffffff !important; opacity: 1 !important;
                transition: transform 0.15s ease, border-color 0.15s ease;
                {look}
            }}
            .st-key-game_opt_{i} button p {{
                font-weight: 600; white-space: normal; text-shadow: 0 1px 3px #000000;
            }}""")
    if not answered:
        css.append(f"""
            [class*="st-key-game_opt_"] button:hover {{
                transform: scale(1.03); border-color: {GREEN} !important;
            }}""")
    return "".join(css)


def show(reviews, movieList):
    """Draw the game: total reviews, the current question, three choices, and Exit."""
    game = st.session_state.game
    questions = len(game['rounds'])

    top, exitCol = st.columns([5, 1], vertical_alignment="center")
    with top:
        st.subheader(f"Total reviews: {game['reviewCount']}")
    with exitCol:
        with st.container(horizontal=True, horizontal_alignment="right"):
            st.button("Exit", key="game_exit", on_click=stop, width=120)
    st.html(f"""<style>.st-key-game_exit button {{
        background:{RED} !important; border-color:{RED} !important; color:#ffffff !important;
    }}</style>""")

    if game['pos'] >= questions:
        st.markdown(f"### Done! You got **{game['score']} of {questions}** right.")
        st.button("Play again", key="game_again", type="primary",
                  on_click=start, args=(reviews, movieList))
        return

    st.caption(f"Question {game['pos'] + 1} of {questions} · Score: {game['score']}")
    if game['kind'] == 'review':
        review = reviews[game['review']]
        question, hintCol = st.columns([5, 1], vertical_alignment="center")
        with question:
            st.markdown("**Which film is this review for?**")
        with hintCol:
            with st.container(horizontal=True, horizontal_alignment="right"):
                hint = f"You rated it {review.rating:g}★" if review.rating else "You didn't rate this one."
                st.button("💡 Hint", key="game_hint", help=hint, width=120)  # hover shows the rating
        st.html(f"""
            <div style="border-left:4px solid {GREEN};padding:12px 16px;border-radius:4px;
                        background:rgba(128,128,128,0.08);white-space:pre-wrap;line-height:1.5;">
                {html.escape(_hideTitle(review.text, review.name))}
            </div>""")
    else:
        st.markdown(f"### Which film did you rate {game['rating']:g}★?")

    answered = game['picked'] is not None
    with st.container(horizontal=True, horizontal_alignment="center", gap="large"):
        for i, film in enumerate(game['options']):
            st.button(_label(film), key=f"game_opt_{i}", width=POSTER_WIDTH,
                      disabled=answered, on_click=_pick, args=(i,))
    st.html(f"<style>{_posterStyles(game)}</style>")

    if answered:
        if game['picked'] == game['answer']:
            st.success("Correct!")
        elif game['kind'] == 'rating':
            picked = game['options'][game['picked']]
            st.error(f"Not quite, it was {_label(game['options'][game['answer']])}. "
                     f"You gave {_label(picked)} {_ratedFilms(movieList)[picked]:g}★.")
        else:
            st.error(f"Not quite, it was {_label(game['options'][game['answer']])}.")
        last = game['pos'] + 1 >= questions
        st.button("See score" if last else "Next question", key="game_next", type="primary",
                  on_click=_next, args=(reviews, movieList))
