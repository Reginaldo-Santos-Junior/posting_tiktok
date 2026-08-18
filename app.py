import datetime as dt
from pathlib import Path

import streamlit as st

import config
from db import init_db, get_session, Job, Clip
from downloader import download_from_url, save_uploaded_file, DisallowedSourceError
from splitter import split_video
from scheduler import start_scheduler

st.set_page_config(page_title="Clip Autoposter", layout="wide")
init_db()

if "scheduler" not in st.session_state:
    st.session_state.scheduler = start_scheduler()

st.title("🎬 Clip Autoposter")
st.caption(
    "Splits a source video you have the rights to into ~1 minute clips and "
    "schedules them to Instagram & TikTok."
)

tab_add, tab_queue, tab_settings = st.tabs(["➕ Add video", "📋 Queue", "⚙️ Settings"])

# ---------------------------------------------------------------- Add video
with tab_add:
    st.subheader("Add a source video")
    source_type = st.radio(
        "Source",
        ["URL (public domain / licensed source)", "Upload a file I own the rights to"],
        horizontal=True,
    )

    url_value, uploaded_file = None, None
    if source_type.startswith("URL"):
        url_value = st.text_input(
            "Video URL",
            placeholder="https://archive.org/details/...",
            help=f"Allowed domains: {', '.join(config.ALLOWED_SOURCE_DOMAINS)}",
        )
    else:
        uploaded_file = st.file_uploader("Upload video file", type=["mp4", "mov", "mkv"])

    caption_template = st.text_area(
        "Caption template",
        value="Part {n} 🎬 #shorts #reels",
        help="Use {n} for the clip number.",
    )
    start_time = st.time_input("First post time (today, UTC)", value=dt.datetime.utcnow().time())
    interval_minutes = st.number_input(
        "Minutes between posts", min_value=5, value=config.POST_INTERVAL_MINUTES, step=5
    )

    if st.button("Process & queue clips", type="primary"):
        session = get_session()
        try:
            job = Job(source_url=url_value or (uploaded_file.name if uploaded_file else ""))
            session.add(job)
            session.commit()

            with st.spinner("Getting source video..."):
                if url_value:
                    video_path = download_from_url(url_value, job.id)
                elif uploaded_file:
                    video_path = save_uploaded_file(uploaded_file, job.id)
                else:
                    st.error("Provide a URL or upload a file.")
                    st.stop()

            job.status = "downloaded"
            session.commit()

            with st.spinner("Splitting into ~60s clips..."):
                clip_paths = split_video(Path(video_path), job.id)

            job.status = "split"
            session.commit()

            base_time = dt.datetime.combine(dt.date.today(), start_time)
            for i, clip_path in enumerate(clip_paths):
                public_url = ""
                if config.PUBLIC_CLIP_BASE_URL:
                    public_url = f"{config.PUBLIC_CLIP_BASE_URL}/job_{job.id}/{clip_path.name}"

                clip = Clip(
                    job_id=job.id,
                    file_path=str(clip_path),
                    public_url=public_url,
                    caption=caption_template.replace("{n}", str(i + 1)),
                    order_index=i,
                    scheduled_for=base_time + dt.timedelta(minutes=interval_minutes * i),
                )
                session.add(clip)

            job.status = "done"
            session.commit()
            st.success(f"Queued {len(clip_paths)} clips from job #{job.id}.")

        except DisallowedSourceError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Something went wrong: {e}")
        finally:
            session.close()

# --------------------------------------------------------------------- Queue
with tab_queue:
    st.subheader("Posting queue")
    session = get_session()
    try:
        clips = session.query(Clip).order_by(Clip.scheduled_for.asc()).all()
        if not clips:
            st.info("No clips queued yet.")
        for clip in clips:
            cols = st.columns([1, 3, 2, 2, 2])
            cols[0].write(f"#{clip.id}")
            cols[1].write(clip.caption)
            cols[2].write(clip.scheduled_for.strftime("%Y-%m-%d %H:%M") if clip.scheduled_for else "-")
            cols[3].write(clip.status)
            ig = "✅" if clip.posted_instagram else "—"
            tk = "✅" if clip.posted_tiktok else "—"
            cols[4].write(f"IG {ig} / TT {tk}")
            if clip.error_message:
                st.caption(f"⚠️ {clip.error_message}")
    finally:
        session.close()

# ------------------------------------------------------------------ Settings
with tab_settings:
    st.subheader("Environment")
    st.write(
        "Credentials are read from a `.env` file (copy `.env.example` to `.env` "
        "and fill in your own IG/TikTok app credentials)."
    )
    st.code(
        f"""IG_ACCESS_TOKEN         = {"set" if config.IG_ACCESS_TOKEN else "MISSING"}
IG_BUSINESS_ACCOUNT_ID  = {"set" if config.IG_BUSINESS_ACCOUNT_ID else "MISSING"}
TIKTOK_ACCESS_TOKEN     = {"set" if config.TIKTOK_ACCESS_TOKEN else "MISSING"}
PUBLIC_CLIP_BASE_URL    = {config.PUBLIC_CLIP_BASE_URL or "MISSING"}
CLIP_LENGTH_SECONDS     = {config.CLIP_LENGTH_SECONDS}
POST_INTERVAL_MINUTES   = {config.POST_INTERVAL_MINUTES}
""",
        language="bash",
    )
    st.warning(
        "Allowed source domains are restricted in config.py "
        f"({', '.join(config.ALLOWED_SOURCE_DOMAINS)}). Only add domains you "
        "have rights to pull content from."
    )
