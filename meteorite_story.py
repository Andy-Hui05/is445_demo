import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

# ------------------------------------------------------------------ setup
st.set_page_config(page_title="Fallen From the Sky", layout="wide")
alt.data_transformers.disable_max_rows()

AUTHORS = "Daria Meshcheriakova, [member 2], [member 3], [member 4]"  # TODO: list every group member
DATA_URL = "https://data.nasa.gov/docs/legacy/meteorite_landings/Meteorite_Landings.csv"
WORLD_URL = "https://cdn.jsdelivr.net/npm/vega-datasets@v1.29.0/data/world-110m.json"
REPO_URL = "https://github.com/Andy-Hui05/is445_demo"
CODE_URL = REPO_URL + "/blob/daria/meteorite_story.py"

TYPE_ORDER = ["Chondrite", "Achondrite", "Iron", "Stony-iron", "Other"]
TYPE_COLORS = ["#4477aa", "#ee6677", "#228833", "#ccbb44", "#999999"]  # categorical, colour-blind friendly
BIG = dict(labelFontSize=15, titleFontSize=16)


def meteorite_type(code):
    """Sort the 466 detailed classes into 5 plain-language families."""
    code = str(code)
    if code.startswith(("Iron", "Relict iron", "Relict Iron")):
        return "Iron"
    if code.startswith(("Pallasite", "Mesosiderite")):
        return "Stony-iron"
    if code.startswith(("Acapulcoite", "Angrite", "Aubrite", "Brachinite", "Diogenite", "Eucrite", "Howardite",
                        "Lodranite", "Lunar", "Martian", "Ureilite", "Winonaite", "Achondrite", "Enst")):
        return "Achondrite"
    if re.match(r"^(Relict (OC|H|L|LL)|Chondrite|OC|LL|L|H|CI|CM|CO|CV|CK|CR|CH|CB|C|EH|EL|E|R|K)(?![a-z])", code):
        return "Chondrite"
    return "Other"


@st.cache_data
def load():
    # NASA's file plus `country` and `iso_a3` columns added by add_country.py (matches each point to a border)
    df = pd.read_csv(Path(__file__).parent / "Meteorite_Landings_with_country.csv")
    df["country"] = df["country"].replace({"United States of America": "United States"})
    df["type"] = df["recclass"].map(meteorite_type)
    df["mass_kg"] = df["mass (g)"] / 1000
    return df


df = load()
# map-ready rows: real coordinates, plausible year
geo = df.dropna(subset=["reclat", "reclong", "year"])
geo = geo[~((geo["reclat"] == 0) & (geo["reclong"] == 0)) & geo["year"].between(1800, 2013)].copy()
geo["place"] = geo["country"].eq("Antarctica").map({True: "Antarctica", False: "Everywhere else"})
geo = geo[["name", "year", "mass_kg", "type", "recclass", "fall", "reclat", "reclong", "place", "country"]]

# ------------------------------------------------------------------ header
st.title("Fallen From the Sky: Where Do We Find Meteorites?")
st.markdown(f"**By {AUTHORS}** · IS 445 Data Visualization, Final Project Part 3")

st.markdown(
    """
When was the last time you looked up at the night sky and wondered what else is out there? Most of us never get
closer than that. But pieces of the sky do come down to us, and people have been collecting them for centuries.

These pieces of sky are called **meteorites**: rocks from space that survive the fall and land on Earth.
The bright streak you might see at night is called a meteor, but only the part that reaches the ground is a meteorite.
Scientists study them to learn what other worlds are made of, and some of the rocks in our data even came from the
Moon and Mars. Over many years, a global group called The Meteoritical Society has recorded **45,716** of them,
and NASA shares that list with everyone. This article uses that list to ask a simple question:
**where on Earth do we find them?**
"""
)

# ------------------------------------------------------------------ central interactive map
st.header("1. Explore the map: where did people find meteorites?")
st.markdown(
    "Use the **year slider** to travel through time and the **type buttons** to pick a kind of meteorite. "
    "Each dot is one meteorite, and bigger dots are heavier ones. Hover over a dot to see its name, year, country and weight. "
    "Notice that the dots are not spread evenly. Each dot is a rock someone **found and wrote down**, not a rock that fell there, "
    "so a map of dots is really a map of where people were looking."
)

c1, c2 = st.columns([3, 2])
with c1:
    year = st.slider("Show meteorites found up to the year:", 1800, 2013, 2013)
with c2:
    pick = st.radio("Type of meteorite:", ["All types"] + TYPE_ORDER, horizontal=True)

view = geo[geo["year"] <= year]
if pick != "All types":
    view = view[view["type"] == pick]

m1, m2, m3 = st.columns(3)
m1.metric("Meteorites on the map", f"{len(view):,}")
share = (view["place"] == "Antarctica").mean() * 100 if len(view) else 0
m2.metric("Found in Antarctica", f"{share:.0f}%")
m3.metric("Heaviest shown", f"{view['mass_kg'].max():,.0f} kg" if len(view) else "none")

countries = alt.topo_feature(WORLD_URL, "countries")
base = (
    alt.Chart(countries)
    .mark_geoshape(fill="#eceff3", stroke="white")
    .project("equirectangular")
    .properties(width=1100, height=560)
)
dots = (
    alt.Chart(view)
    .mark_circle(opacity=0.55, stroke="white", strokeWidth=0.3)
    .encode(
        longitude="reclong:Q",
        latitude="reclat:Q",
        size=alt.Size(
            "mass_kg:Q",
            scale=alt.Scale(type="sqrt", range=[8, 900], domain=[0, 1000]),
            legend=alt.Legend(title="Weight (kg)", titleFontSize=16, labelFontSize=14, symbolFillColor="#888"),
        ),
        color=alt.Color(
            "type:N",
            scale=alt.Scale(domain=TYPE_ORDER, range=TYPE_COLORS),
            legend=alt.Legend(title="Type", titleFontSize=16, labelFontSize=14, symbolSize=200),
        ),
        tooltip=[
            alt.Tooltip("name:N", title="Name"),
            alt.Tooltip("year:Q", title="Year found", format="d"),
            alt.Tooltip("country:N", title="Country"),
            alt.Tooltip("type:N", title="Type"),
            alt.Tooltip("mass_kg:Q", title="Weight (kg)", format=",.2f"),
            alt.Tooltip("fall:N", title="Seen falling or found later"),
        ],
    )
)
st.altair_chart(
    (base + dots).properties(title=alt.TitleParams(f"Meteorites recorded up to {year}", fontSize=20)),
    width='stretch',
)
st.caption(
    "Each meteorite is placed at the spot where it was recorded. About 7,300 of the 45,716 have no usable location, "
    "so they are left off the map. Colours show the type (see the guide below). Weights above 1,000 kg are drawn at the largest size."
)

# ---- which countries? (uses the same slider and type buttons as the map)
st.subheader("Which countries have the most?")
top = view["country"].value_counts().head(10).index.tolist()
by_country = view[view["country"].isin(top)].groupby(["country", "type"]).size().reset_index(name="count")
country_chart = (
    alt.Chart(by_country)
    .mark_bar()
    .encode(
        y=alt.Y("country:N", sort=top, title=None, axis=alt.Axis(labelLimit=250, **BIG)),
        x=alt.X("count:Q", title="Number of meteorites", axis=alt.Axis(format=",d", **BIG)),
        color=alt.Color(
            "type:N", title="Type",
            scale=alt.Scale(domain=TYPE_ORDER, range=TYPE_COLORS),
            legend=alt.Legend(titleFontSize=16, labelFontSize=14, orient="bottom-right"),
        ),
        order=alt.Order("type:N", sort="ascending"),
        tooltip=[alt.Tooltip("country:N", title="Country"), alt.Tooltip("type:N", title="Type"),
                 alt.Tooltip("count:Q", title="Meteorites", format=",")],
    )
    .properties(height=380, title=alt.TitleParams(f"Top 10 countries, meteorites recorded up to {year}", fontSize=18))
)
st.altair_chart(country_chart, width='stretch')
st.caption(
    "A bar chart fits because we compare counts across separate countries. Each bar is split by meteorite type, using the same colours as the map. "
    "It follows the slider and type buttons above. Antarctica is counted as its own place, and each meteorite is assigned to the country whose border contains its location."
)

st.subheader("What do the types look like up close?")
IMG = Path(__file__).parent / "images"
PHOTOS = [
    ("Chondrite", "chondrite.png", "Ordinary chondrite (Viñales meteorite)", "James St. John",
     "CC BY 2.0", "https://commons.wikimedia.org/wiki/File:Ordinary_chondrite_(Vi%C3%B1ales_Meteorite)_17.jpg"),
    ("Achondrite", "achondrite.png", "Eucrite (Millbillillie meteorite)", "James St. John",
     "CC BY 2.0", "https://commons.wikimedia.org/wiki/File:Eucrite_(Vestan_basalt)_(Millbillillie_Meteorite,_4.564-4.566_Ga).jpg"),
    ("Iron", "iron.png", "Polished iron slice", "Ra'ike",
     "CC BY-SA 3.0", "https://commons.wikimedia.org/wiki/File:Iron-Meteorite_-_surface_grinding_with_Widmanst%C3%A4tten_pattern.jpg"),
    ("Stony-iron", "stony-iron.png", "Pallasite (Esquel meteorite)", "Marie-Lan Taÿ Pamart",
     "CC BY 4.0", "https://commons.wikimedia.org/wiki/File:Esquel_pallasite_MNHN_Min%C3%A9ralogie.jpg"),
]
for col, (kind, fname, what, who, lic, link) in zip(st.columns(4), PHOTOS):
    with col:
        st.image(str(IMG / fname), width='stretch')
        st.markdown(f"**{kind}**  \n{what}  \n<small>Photo: [{who}]({link}), {lic}</small>", unsafe_allow_html=True)

with st.expander("What do the five types mean?"):
    st.markdown(
        """
- **Chondrite (blue):** "primitive" stony rock, leftovers from when the planets formed. The most common by far.
- **Achondrite (red):** stony rock that melted once, including pieces from the Moon and Mars.
- **Iron (green):** solid metal (iron and nickel), the heaviest kind, from the cores of broken-up asteroids.
- **Stony-iron (yellow):** a mix of metal and stone.
- **Other (grey):** unknown or unsorted.
"""
    )

# ------------------------------------------------------------------ story + contextual viz 1
st.header("2. Where the meteorites are")
st.markdown(
    """
Look at the bottom of the map. By 2013, **about 7 of every 10 meteorites on it were found in Antarctica**, a continent where
almost nobody lives. Next come Oman, the United States and Libya. Space rocks do not aim for the South Pole. On Antarctica's
white ice a dark rock is easy to spot, while on ordinary ground it gets buried or blends in. Scientists simply walk the ice
and collect them. Japanese expeditions picked up their first Antarctic meteorites in
[1969](https://ntrs.nasa.gov/citations/20160007502), and a US program has searched there every year
[since 1976](https://caslabs.case.edu/ansmet/faqs/).
"""
)

st.header("3. Seen falling vs found later")
decades = (
    df[df["year"].between(1800, 2009)]
    .assign(decade=lambda d: (d["year"] // 10 * 10).astype(int))
    .groupby(["decade", "fall"]).size().reset_index(name="count")
    .replace({"fall": {"Fell": "Seen falling", "Found": "Found later on the ground"}})
)
line = (
    alt.Chart(decades)
    .mark_line(point=alt.OverlayMarkDef(size=70), strokeWidth=3)
    .encode(
        x=alt.X("decade:O", title="Decade (1800 means 1800 to 1809)", axis=alt.Axis(labelAngle=-45, **BIG)),
        y=alt.Y("count:Q", title="Meteorites recorded in that decade", axis=alt.Axis(format=",d", **BIG)),
        color=alt.Color(
            "fall:N",
            title="How it was discovered",
            scale=alt.Scale(domain=["Seen falling", "Found later on the ground"], range=["#ee7733", "#0077bb"]),
            legend=alt.Legend(titleFontSize=16, labelFontSize=14, orient="top-left"),
        ),
        tooltip=[alt.Tooltip("decade:O", title="Decade"), alt.Tooltip("fall:N", title="Discovery"),
                 alt.Tooltip("count:Q", title="Meteorites", format=",")],
    )
    .properties(height=380, title=alt.TitleParams("Meteorites seen falling stay steady; meteorites found on the ground explode", fontSize=18))
)
st.altair_chart(line, width='stretch')
st.caption(
    "Our own chart, made from the NASA data (code: " + f"[streamlit_app.py]({CODE_URL})" + "). "
    "A line chart fits because time runs left to right. The 2010s are left out because the data ends in 2013, so that decade is incomplete. "
    "Two colours are enough because there are only two groups."
)
st.markdown(
    """
There are two ways a meteorite makes it into the list. Some are **seen falling**: a fireball, a crash, and someone goes to find the rock.
Others are **found later** lying on the ground. These two groups come from very different places. The countries with the most
"seen falling" meteorites are the United States, India, China and France, all places with many people to witness one. The countries
with the most "found later" meteorites are Antarctica, Oman and Libya, places where almost nobody lives but where people go to search.
The decade chart shows the same split in time. Meteorites seen falling stay steady at roughly 50 to 90 per decade. Those found on the
ground jump from 335 in the 1960s to 4,909 in the 1970s, and reach 17,698 in the 2000s.
"""
)

# ------------------------------------------------------------------ contextual viz 2
st.header("4. The search moves")
st.markdown(
    "This chart splits the meteorites that have a known location into **Antarctica** and **everywhere else**, decade by decade."
)
where = (
    geo[geo["year"] >= 1950]
    .assign(decade=lambda d: (d["year"] // 10 * 10).astype(int))
    .groupby(["decade", "place"]).size().reset_index(name="count")
)
where = where[where["decade"] <= 2000]
bars = (
    alt.Chart(where)
    .mark_bar()
    .encode(
        x=alt.X("decade:O", title="Decade (1950 means 1950 to 1959)", axis=alt.Axis(labelAngle=0, **BIG)),
        y=alt.Y("count:Q", title="Meteorites recorded in that decade", axis=alt.Axis(format=",d", **BIG)),
        color=alt.Color(
            "place:N",
            title="Where",
            scale=alt.Scale(domain=["Antarctica", "Everywhere else"], range=["#0077bb", "#bbbbbb"]),
            legend=alt.Legend(titleFontSize=16, labelFontSize=14, orient="top-left"),
        ),
        order=alt.Order("place:N", sort="ascending"),
        tooltip=[alt.Tooltip("decade:O", title="Decade"), alt.Tooltip("place:N", title="Where"),
                 alt.Tooltip("count:Q", title="Meteorites", format=",")],
    )
    .properties(height=380, title=alt.TitleParams("Antarctica powered the jump that started in the 1970s", fontSize=18))
)
st.altair_chart(bars, width='stretch')
st.caption(
    "Our own chart, made from the NASA data (code: " + f"[streamlit_app.py]({CODE_URL})" + "). "
    "A stacked bar chart fits because each decade is a total made of two parts. "
    "A meteorite counts as Antarctic when its location falls inside the Antarctica border in our country data. Meteorites with no location are not counted."
)
st.markdown(
    """
The search did not stay in one place. In the 1970s, teams began combing the Antarctic ice, and 4,398 meteorites were recorded there
that decade. In the 1990s, the biggest haul outside Antarctica came from Libya (1,159), and in the 2000s from Oman (2,482).
Both are hot, dry desert, which likely makes a dark rock on pale sand easy to see and slow to wear away. Each time people
started searching a new place, the totals jumped there.
"""
)

# ------------------------------------------------------------------ contextual viz 3 (extra): size by type
st.header("5. What they look like and how big they are")
typed = df[df["mass_kg"] > 0].groupby("type")["mass_kg"].median().reindex(TYPE_ORDER).reset_index()
size_bars = (
    alt.Chart(typed)
    .mark_bar()
    .encode(
        y=alt.Y("type:N", sort=TYPE_ORDER, title=None, axis=alt.Axis(**BIG)),
        x=alt.X("mass_kg:Q", title="Typical (median) weight in kilograms", axis=alt.Axis(format=",.0f", **BIG)),
        color=alt.Color("type:N", scale=alt.Scale(domain=TYPE_ORDER, range=TYPE_COLORS), legend=None),
        tooltip=[alt.Tooltip("type:N", title="Type"), alt.Tooltip("mass_kg:Q", title="Median weight (kg)", format=",.2f")],
    )
    .properties(height=260, title=alt.TitleParams("A typical iron meteorite weighs about 350 times more than a typical chondrite", fontSize=18))
)
labels = size_bars.mark_text(align="left", dx=5, fontSize=15).encode(text=alt.Text("mass_kg:Q", format=",.2f"))
st.altair_chart(size_bars + labels, width='stretch')
st.caption(
    "Our own chart, made from the NASA data (code: " + f"[streamlit_app.py]({CODE_URL})" + "). "
    "A bar chart fits because we compare one number across separate categories, and the colours match the map above. "
    "We use the median (the middle value) because a few giant meteorites would distort an average."
)
st.markdown(
    """
Most meteorites are small. The middle one weighs about 33 grams (a few coins in your hand), two thirds weigh under 100 grams, and only
about 3% weigh more than 10 kilograms. Over 9 in 10 are the stony kind we call chondrites. Iron meteorites are different: they are heavy
lumps of metal, and the five biggest on record are all iron, led by **Hoba** in Namibia at about 60,000 kg. Where you look changes what
you find. In Antarctica 96% are chondrites, with a median of 13 grams, and iron is just 0.6%. Everywhere else the median is 345 grams
and iron is 8.1%.
"""
)

# ------------------------------------------------------------------ takeaway + sources
st.header("What to take away")
st.markdown(
    """
A map of meteorites is a map of **searching**. Ask of any data map: *where was anyone looking?*
"""
)

st.header("Data sources and credits")
st.markdown(
    f"""
- **Meteorite Landings dataset.** The Meteoritical Society, published by NASA Open Data Portal.
  Dataset page: [data.nasa.gov/dataset/meteorite-landings](https://data.nasa.gov/dataset/meteorite-landings).
  Direct CSV: [Meteorite_Landings.csv]({DATA_URL}). 45,716 rows. The portal lists the license as "not specified".
- **World map shapes.** Natural Earth, via the [vega-datasets](https://github.com/vega/vega-datasets) project (`world-110m.json`).
- **Country borders for matching** (`world_country_boundaries.csv`, from Natural Earth country boundaries). Our script `add_country.py` checks which border each meteorite sits inside and adds a `country` column ([code]({REPO_URL}/blob/daria/add_country.py)). Four meteorites in open ocean get no country.
- **Meteorite photos** (section 1): from Wikimedia Commons, used under Creative Commons licenses. Photographers, licenses and links are listed under each photo. The "Other" type has no photo because it is just unsorted rocks.
- **Charts in sections 2, 3 and 4** were made by our group from the dataset above. Code: [streamlit_app.py]({CODE_URL}).
- **Data cleaning.** We removed meteorites with no year or location, with a location of exactly (0, 0) (probably missing, not real),
  and with years outside 1800 to 2013. We sorted the 466 detailed classes into five families by the first letters of their class code.
- **Source code and data for this app:** [GitHub repository]({REPO_URL}).
"""
)
