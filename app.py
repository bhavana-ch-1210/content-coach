import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
NEEDED = ["posted_at", "format", "likes", "comments", "shares", "hashtags"]

st.set_page_config(page_title="Instagram Content Coach", page_icon="📸")
st.title("Instagram Content Coach")
st.write("Upload your posts to find out what to post next.")

file = st.file_uploader("Posts CSV", type="csv")
if not file:
    st.info("No data yet? Upload sample_posts.csv to try it.")
    st.stop()

df = pd.read_csv(file)
missing = [c for c in NEEDED if c not in df.columns]
if missing:
    st.error(f"Your CSV is missing these columns: {', '.join(missing)}")
    st.stop()

df["posted_at"] = pd.to_datetime(df["posted_at"])
df["score"] = df.likes + 2 * df.comments + 3 * df.shares
df["day"] = df.posted_at.dt.day_name()
df["hour"] = df.posted_at.dt.hour
tags = df.assign(tag=df.hashtags.fillna("").str.split()).explode("tag").dropna(subset=["tag"])


def best(data, column):
    """Highest average score, ignoring groups with fewer than 3 posts."""
    g = data.groupby(column)["score"].agg(["mean", "count"])
    enough = g[g["count"] >= 3]
    return (enough if len(enough) else g)["mean"].sort_values(ascending=False)


st.subheader("Your next post")
st.success(
    f"Post a **{best(df, 'format').index[0]}** on **{best(df, 'day').index[0]}** "
    f"around **{best(df, 'hour').index[0]}:00** with "
    f"{' '.join(best(tags, 'tag').index[:5])}"
)
st.caption("Each choice is picked separately from past averages. Treat it as an idea to test.")

st.subheader("When your posts do best")
heat = df.pivot_table(index="day", columns="hour", values="score", aggfunc="mean").reindex(DAYS)
fig, ax = plt.subplots(figsize=(9, 4))
image = ax.imshow(heat, aspect="auto", cmap="magma")
ax.set_xticks(range(len(heat.columns)), heat.columns)
ax.set_yticks(range(7), DAYS)
ax.set_xlabel("Hour posted (blank means no posts)")
fig.colorbar(image, label="Average score")
st.pyplot(fig)

st.subheader("Hashtag report card")
report = tags.groupby("tag")["score"].agg(average="mean", posts="count")
overall = df.score.mean()
report["verdict"] = "test"
report.loc[(report.posts >= 3) & (report.average >= overall), "verdict"] = "keep"
report.loc[(report.posts >= 3) & (report.average < overall), "verdict"] = "drop"
st.dataframe(report.sort_values("average", ascending=False).round(0))
