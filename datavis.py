import altair as alt
import pandas as pd

CHART_HEIGHT = 360

# One blue per theme, each checked for contrast against Streamlit's light/dark background.
COLORS = {
    'light': {'bar': '#257de0', 'label': '#666666'},
    'dark':  {'bar': '#338ced', 'label': '#9c9c9c'},
}
# Gold for star ratings, one per theme; both clear 3:1 contrast on their background.
GOLD = {'light': '#c08a00', 'dark': '#d4a017'}
# Deep green for films per year, one per theme; both pass the contrast check.
DEEP_GREEN = {'light': '#1a7f37', 'dark': '#239a45'}
# Purple for films per month, one per theme; both pass the contrast check.
PURPLE = {'light': '#7c3aed', 'dark': '#9d6bf2'}

MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
               'August', 'September', 'October', 'November', 'December']

DECADES = ['60s or before', '70s', '80s', '90s', '2000s', '2010s', '2020s']


def _decadeOf(year):
    if year < 1970:
        return '60s or before'
    if year >= 2000:
        return f'{year // 10 * 10}s'
    return f'{year // 10 % 10 * 10}s'


def _columnChart(data, xField, xTitle, order, theme, yTitle='Films', barColors=None):
    """Columns with rounded tops, the count on each cap, and a hover tooltip.
    Fills the width it's given; height is fixed so it fits on screen."""
    colors = dict(COLORS.get(theme, COLORS['light']))
    if barColors:
        colors['bar'] = barColors.get(theme, barColors['light'])
    x = alt.X(f'{xField}:N', sort=order, title=xTitle,
              axis=alt.Axis(labelAngle=0, ticks=False, domain=True, labelPadding=8))
    # Every column carries its count, so no y-axis or grid; headroom keeps the top label inside.
    top = max(int(data['Films'].max()), 1)
    y = alt.Y('Films:Q', title=None, axis=None, scale=alt.Scale(domain=[0, top * 1.12], nice=False))
    base = alt.Chart(data).encode(x=x, y=y)
    bars = base.mark_bar(
        color=colors['bar'],
        width=alt.RelativeBandSize(0.6 if len(order) > 4 else 0.35),  # few columns: keep them slim
        cornerRadiusTopLeft=4, cornerRadiusTopRight=4,
    ).encode(tooltip=[alt.Tooltip(f'{xField}:N', title=xTitle), alt.Tooltip('Films:Q', title=yTitle)])
    labels = base.mark_text(dy=-8, color=colors['label'], fontSize=12).encode(
        text=alt.condition(alt.datum.Films > 0, 'Films:Q', alt.value('')))
    return (bars + labels).properties(height=CHART_HEIGHT).configure_view(strokeWidth=0)


def _emptyChart(message):
    return alt.Chart(pd.DataFrame({'t': [message]})).mark_text(fontSize=14, color='#888888').encode(
        text='t:N').properties(height=120).configure_view(strokeWidth=0)


def decades(movieList, theme='light'):
    """Films watched, grouped by the decade they were released."""
    counts = {d: 0 for d in DECADES}
    for movie in movieList:
        decade = _decadeOf(movie.year)
        if decade in counts:
            counts[decade] += 1
    data = pd.DataFrame({'Decade': DECADES, 'Films': [counts[d] for d in DECADES]})
    top = max(DECADES, key=lambda d: counts[d])
    caption = f'{len(movieList)} films · most were released in the {top}'
    return _columnChart(data, 'Decade', 'Release decade', DECADES, theme), caption


def ratingDistribution(movieList, theme='light'):
    """How many films got each star rating (0.5 to 5)."""
    steps = [x / 2 for x in range(1, 11)]
    counts = {s: 0 for s in steps}
    for movie in movieList:
        if movie.rating in counts:
            counts[movie.rating] += 1
    rated = sum(counts.values())
    if rated == 0:
        return _emptyChart('No ratings found. Make sure ratings.csv is in the folder you uploaded.'), None
    labels = [f'{s:g}★' for s in steps]
    data = pd.DataFrame({'Rating': labels, 'Films': [counts[s] for s in steps]})
    average = sum(s * n for s, n in counts.items()) / rated
    caption = f'{rated} rated films · average {average:.2f}★'
    return _columnChart(data, 'Rating', 'Rating', labels, theme, barColors=GOLD), caption


def moviesPerYear(movieList, theme='light'):
    """Films logged in each calendar year (from watched.csv's Date column)."""
    counts = {}
    for movie in movieList:
        if movie.date[:4].isdigit():
            y = int(movie.date[:4])
            counts[y] = counts.get(y, 0) + 1
    if not counts:
        return _emptyChart('No dates found.'), None
    years = [str(y) for y in range(min(counts), max(counts) + 1)]
    data = pd.DataFrame({'Year': years, 'Films': [counts.get(int(y), 0) for y in years]})
    busiest = max(counts, key=counts.get)
    caption = f'Busiest year: {busiest}, with {counts[busiest]} films logged'
    return _columnChart(data, 'Year', 'Year logged', years, theme, barColors=DEEP_GREEN), caption


def moviesPerMonth(movieList, theme='light'):
    """Films logged in each month of the year, all years added together."""
    counts = [0] * 12
    for movie in movieList:
        month = movie.date[5:7]
        if movie.date[:4].isdigit() and month.isdigit() and 1 <= int(month) <= 12:
            counts[int(month) - 1] += 1
    if not any(counts):
        return _emptyChart('No dates found.'), None
    data = pd.DataFrame({'Month': MONTHS, 'Films': counts})
    busiest = max(range(12), key=lambda i: counts[i])
    caption = f'{sum(counts)} films · most were logged in {MONTH_NAMES[busiest]} ({counts[busiest]})'
    return _columnChart(data, 'Month', 'Month logged', MONTHS, theme, barColors=PURPLE), caption
