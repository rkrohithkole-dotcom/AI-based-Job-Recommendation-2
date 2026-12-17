import hashlib
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd
import streamlit as st

from modules.recommendation_engine import (
    extract_skills,
    rank_jobs,
    summarize_skill_gaps,
)
from modules.resume_parser import ResumeParsingError, parse_resume
from modules.authentication import (
    create_users_table,
    get_user_directory,
    get_user_profile,
    login_user,
    register_user,
)

st.set_page_config(
    page_title="AI Based Job Recommendation",
    page_icon=":material/work:",
    layout="wide",
    initial_sidebar_state="expanded",
)

create_users_table()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.logged_in:
    st.html(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at 12% 18%, rgba(124, 58, 237, 0.28), transparent 32rem),
                radial-gradient(circle at 88% 82%, rgba(37, 99, 235, 0.20), transparent 34rem),
                linear-gradient(135deg, #080F24 0%, #101A3A 58%, #17143B 100%);
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        .st-key-auth-brand,
        .st-key-auth-card {
            border-radius: 20px;
        }
        .st-key-auth-brand {
            min-height: 560px;
            border: 1px solid rgba(196, 181, 253, 0.16);
            background: linear-gradient(145deg, rgba(20, 33, 69, 0.96), rgba(44, 31, 91, 0.88));
            box-shadow: 0 24px 70px rgba(4, 8, 24, 0.38);
        }
        .st-key-auth-card {
            border: 1px solid rgba(196, 181, 253, 0.20);
            background: rgba(12, 22, 48, 0.94);
            box-shadow: 0 24px 70px rgba(4, 8, 24, 0.42);
        }
        .st-key-auth-card h1,
        .st-key-auth-card h2,
        .st-key-auth-card h3,
        .st-key-auth-card [data-testid="stMarkdownContainer"],
        .st-key-auth-card [data-testid="stMarkdownContainer"] *,
        .st-key-auth-card [data-testid="stCaptionContainer"],
        .st-key-auth-card [data-testid="stCaptionContainer"] *,
        .st-key-auth-card [data-testid="stWidgetLabel"],
        .st-key-auth-card [data-testid="stWidgetLabel"] *,
        .st-key-auth-card label,
        .st-key-auth-card label * {
            color: #F1F5F9 !important;
        }
        .st-key-auth-card [data-testid="stCaptionContainer"],
        .st-key-auth-card [data-testid="stCaptionContainer"] * {
            color: #E2E8F0 !important;
            opacity: 1 !important;
        }
        .st-key-auth-card [data-testid="stSegmentedControl"] button {
            color: #F8FAFC !important;
        }
        .st-key-auth-card [role="radiogroup"] [role="radio"],
        .st-key-auth-card [role="radiogroup"] [role="radio"] *,
        .st-key-auth-card [role="radiogroup"] label,
        .st-key-auth-card [role="radiogroup"] label * {
            color: #172436 !important;
        }
        .st-key-auth-card input {
            color: #172436 !important;
            background-color: #F8FAFC !important;
        }
        .st-key-auth-card input::placeholder {
            color: #64748B !important;
            opacity: 1;
        }
        .auth-brand-title {
            color: #FFFFFF;
            font-size: 2.15rem;
            font-weight: 700;
            line-height: 1.12;
            letter-spacing: -0.035em;
        }
        .auth-brand-copy {
            color: #C7D2FE;
            line-height: 1.65;
        }
        .auth-badge {
            display: inline-block;
            margin-bottom: 1.1rem;
            padding: 0.38rem 0.72rem;
            border: 1px solid rgba(196, 181, 253, 0.24);
            border-radius: 999px;
            color: #DDD6FE;
            background: rgba(124, 58, 237, 0.18);
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .st-key-auth-brand [data-testid="stMarkdownContainer"] p {
            color: #E2E8F0;
        }
        </style>
        """
    )

    st.markdown("<div style='height: 2.4rem'></div>", unsafe_allow_html=True)
    auth_columns = st.columns([1.1, 0.9], gap="large")

    with auth_columns[0]:
        with st.container(
            border=True,
            key="auth-brand",
            vertical_alignment="center",
            height="stretch",
        ):
            st.markdown(
                """
                <span class="auth-badge">Career intelligence</span>
                <div class="auth-brand-title">AI Based Job Recommendation</div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown(
                """
                <p class="auth-brand-copy">
                Discover roles aligned with your resume, compare your skill profile,
                and identify clear areas for professional growth.
                </p>
                """,
                unsafe_allow_html=True,
            )
            st.markdown(":material/check_circle: Resume skill analysis")
            st.markdown(":material/check_circle: Ranked role recommendations")
            st.markdown(":material/check_circle: Personalized learning gaps")

    with auth_columns[1]:
        with st.container(
            border=True,
            key="auth-card",
            height="stretch",
        ):
            st.markdown("### Welcome")
            st.caption("Sign in or create an account to continue.")

            choice = st.segmented_control(
                "Account access",
                options=["Login", "Register"],
                key="auth_choice",
                width="stretch",
            )

            if choice == "Register":
                name = st.text_input("Full name", key="register_name")
                email = st.text_input("Email", key="register_email")
                password = st.text_input(
                    "Password",
                    type="password",
                    key="register_password",
                    help="Use at least 8 characters.",
                )
                if st.button(
                    "Create account",
                    type="primary",
                    icon=":material/person_add:",
                    width="stretch",
                    key="register_submit",
                ):
                    success, message = register_user(name, email, password)
                    if success:
                        st.success(message)
                    else:
                        st.error(message)
            else:
                email = st.text_input("Email", key="login_email")
                password = st.text_input(
                    "Password",
                    type="password",
                    key="login_password",
                )
                if st.button(
                    "Sign in",
                    type="primary",
                    icon=":material/login:",
                    width="stretch",
                    key="login_submit",
                ):
                    user = login_user(email, password)
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.user = user
                        st.rerun()
                    else:
                        st.error("Invalid email or password.")

            st.caption("Your credentials are stored securely using hashed passwords.")
    st.stop()

ROOT = Path(__file__).resolve().parent
JOBS_PATH = ROOT / "data" / "jobs_dataset.csv"
SKILLS_PATH = ROOT / "data" / "skills_dataset.csv"
SUPPLEMENTAL_SKILLS_PATH = ROOT / "data skills_dataset.csv"

st.markdown(
    """
    <style>
    .stApp {
        background: #f4f7fa;
    }
    h1, h2, h3 {
        letter-spacing: -0.02em;
    }
    .block-container {
        max-width: 1440px;
        padding: 2.2rem 2.5rem 4rem;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #10243a 0%, #142e43 100%);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"],
    [data-testid="stSidebar"] label {
        color: #e8eef5;
    }
    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] [data-baseweb="select"] input {
        color: #172436;
        background: #ffffff;
    }
    [data-testid="stSidebar"] [data-baseweb="tag"] {
        color: #124e4a;
        background: #d7eee9;
        border-color: #b7ddd5;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #aebdca;
    }
    [data-testid="stSidebar"] a {
        color: #b8e3d9 !important;
        text-decoration-color: rgba(184, 227, 217, 0.55);
    }
    [data-testid="stSidebar"] a:hover {
        color: #ffffff !important;
        text-decoration-color: #ffffff;
    }
    .st-key-logout_button button {
        color: #ffffff;
        background: #167d78;
        border-color: #4ea79d;
    }
    .st-key-logout_button button:hover {
        color: #ffffff;
        background: #126861;
        border-color: #8ad2c8;
    }
    .hero {
        position: relative;
        overflow: hidden;
        padding: 2.6rem 2.8rem;
        margin-bottom: 1.6rem;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 24px;
        color: #ffffff;
        background:
            radial-gradient(circle at 88% 18%, rgba(113, 211, 191, 0.22), transparent 25%),
            linear-gradient(120deg, #10243a 0%, #174e59 60%, #167d78 100%);
        box-shadow: 0 18px 44px rgba(18, 49, 67, 0.14);
    }
    .hero-kicker {
        margin: 0 0 0.8rem 0;
        color: #b8e3d9;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.16em;
        text-transform: uppercase;
    }
    .hero h1 {
        margin: 0;
        color: #ffffff;
        font-size: clamp(2rem, 4vw, 3.25rem);
        line-height: 1.12;
        letter-spacing: -0.035em;
    }
    .hero-copy {
        max-width: 720px;
        margin: 1rem 0 0 0;
        color: #dcebed;
        font-size: 1rem;
        line-height: 1.6;
    }
    [data-testid="stMetric"] {
        min-height: 112px;
        padding: 1.15rem 1.25rem;
        border: 1px solid #e4eaf0;
        border-radius: 18px;
        background: #ffffff;
        box-shadow: 0 8px 24px rgba(31, 52, 72, 0.055);
    }
    [data-testid="stMetricLabel"] {
        color: #617287;
        font-size: 0.84rem;
        font-weight: 600;
    }
    [data-testid="stMetricValue"] {
        color: #182a3a;
        font-weight: 700;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #e4eaf0;
        border-radius: 18px;
        background: #ffffff;
        box-shadow: 0 6px 20px rgba(31, 52, 72, 0.045);
    }
    .section-note {
        margin-top: -0.35rem;
        color: #68798d;
        font-size: 0.92rem;
        line-height: 1.55;
    }
    .sidebar-kicker {
        margin-top: -0.4rem;
        color: #9dc8c2;
        font-size: 0.66rem;
        font-weight: 700;
        letter-spacing: 0.13em;
    }
    [data-baseweb="tab-list"] {
        gap: 0.35rem;
        border-bottom: 1px solid #e0e7ee;
    }
    [data-baseweb="tab"] {
        height: 3.2rem;
        padding: 0 1.1rem;
        color: #617287;
        font-weight: 600;
    }
    [data-testid="stFileUploaderDropzone"] {
        border: 1px dashed #a9becb;
        border-radius: 16px;
        background: #f8fbfc;
    }
    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: #167d78;
        background: #f0f8f6;
    }
    [data-testid="stAlert"] {
        border-radius: 14px;
    }
    [data-testid="stExpander"] {
        border-color: #e4eaf0;
        border-radius: 14px;
        background: #ffffff;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        transition: border-color 160ms ease, box-shadow 160ms ease;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #c8d8df;
        box-shadow: 0 10px 28px rgba(31, 52, 72, 0.075);
    }
    div.stButton > button,
    div.stDownloadButton > button {
        min-height: 2.8rem;
        border-radius: 10px;
        font-weight: 650;
    }
    @media (max-width: 760px) {
        .block-container {
            padding: 1.25rem 1rem 2.5rem;
        }
        .hero {
            padding: 1.7rem 1.4rem;
            border-radius: 18px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    jobs = pd.read_csv(JOBS_PATH)
    skills = pd.read_csv(SKILLS_PATH)
    if "skill" not in skills.columns:
        raise ValueError("skills_dataset.csv must contain a 'skill' column.")

    skills["skill"] = skills["skill"].astype("string").str.strip()
    if SUPPLEMENTAL_SKILLS_PATH.exists():
        supplemental_skills = pd.read_csv(SUPPLEMENTAL_SKILLS_PATH)
        if "skill" not in supplemental_skills.columns:
            raise ValueError(
                "The supplemental skills CSV must contain a 'skill' column."
            )

        additional_rows = pd.DataFrame(
            {"skill": supplemental_skills["skill"]}
        )
        if "category" in skills.columns:
            additional_rows["category"] = "Other"
        skills = pd.concat(
            [skills, additional_rows.reindex(columns=skills.columns)],
            ignore_index=True,
        )

    skill_keys = (
        skills["skill"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.casefold()
    )
    skills = skills.loc[
        skill_keys.ne("") & ~skill_keys.duplicated(keep="first")
    ].reset_index(drop=True)
except FileNotFoundError as exc:
    st.error(f"Dataset file not found: {exc}. Check that the data folder is beside app.py.")
    st.stop()
except Exception as exc:
    st.exception(exc)
    st.stop()

skill_options = sorted(skills["skill"].dropna().astype(str).unique())
category_count = skills["category"].nunique() if "category" in skills.columns else 0

with st.sidebar:
    st.markdown("## 💼 Career Atlas")
    st.markdown(
        '<p class="sidebar-kicker">CAREER INTELLIGENCE WORKSPACE</p>',
        unsafe_allow_html=True,
    )
    st.markdown(f"Signed in as **{st.session_state.user['name']}**")
    if st.button(
        "Log out",
        icon=":material/logout:",
        width="stretch",
        key="logout_button",
    ):
        st.session_state.logged_in = False
        st.session_state.user = None
        st.rerun()
    workspace_page = st.radio(
        "Navigate",
        options=["Career workspace", "My dashboard", "User database"],
        key="workspace_navigation",
    )
    st.divider()
    st.markdown("### Quick access")
    st.markdown("[Jump to the ATS analyzer](#ats-resume-analyzer)")
    st.divider()
    st.markdown("### A clearer career view")
    st.markdown(
        "Connect your experience to sample roles and see which skills could support your next move."
    )
    st.divider()
    st.caption("SAMPLE DATA · LOCAL PROCESSING")
    st.caption("Your resume stays in this local app session.")

if workspace_page == "My dashboard":
    st.title(
        f"Welcome back, {st.session_state.user['name']}",
        icon=":material/account_circle:",
    )
    st.markdown(
        '<p class="section-note">Your account overview and career activity in this session.</p>',
        unsafe_allow_html=True,
    )

    profile = get_user_profile(int(st.session_state.user["id"]))
    if profile is None:
        st.warning(
            "The saved account record was not found. Showing the signed-in session details."
        )
        profile = st.session_state.user

    resume_completed = "resume_analysis" in st.session_state
    ats_completed = "ats_result" in st.session_state
    account_metrics = st.columns(3)
    account_metrics[0].metric(
        "Resume match",
        "Complete" if resume_completed else "Not started",
        icon=":material/description:",
        border=True,
    )
    account_metrics[1].metric(
        "ATS review",
        "Complete" if ats_completed else "Not started",
        icon=":material/fact_check:",
        border=True,
    )
    account_metrics[2].metric(
        "Account status",
        str(profile.get("status", "Not available")),
        icon=":material/verified_user:",
        border=True,
    )

    st.subheader("Account details")
    with st.container(border=True):
        account_columns = st.columns(2)
        with account_columns[0]:
            st.markdown(f"**Name**  \n{profile.get('name', 'Not available')}")
            st.markdown(f"**Email**  \n{profile.get('email', 'Not available')}")
        with account_columns[1]:
            st.markdown(f"**Role**  \n{profile.get('role', 'Not available')}")
            st.markdown(
                f"**Member since**  \n{profile.get('created_at') or 'Not available'}"
            )

    resume_analysis = st.session_state.get("resume_analysis")
    ats_analysis = st.session_state.get("ats_result")
    recommendations = (
        resume_analysis.get("recommendations", []) if resume_analysis else []
    )
    detected_skills = (
        resume_analysis.get("detected_skills", []) if resume_analysis else []
    )
    top_recommendation = recommendations[0] if recommendations else None
    top_role_relevance = (
        f"{top_recommendation['relevance_score']:.1f}%"
        if top_recommendation
        else "Not analyzed"
    )
    ats_score = (
        f"{ats_analysis['overall_score']}/100"
        if ats_analysis and ats_analysis.get("overall_score") is not None
        else "Not analyzed"
    )

    st.subheader("Career insights")
    insight_metrics = st.columns(3)
    insight_metrics[0].metric(
        "Top role relevance",
        top_role_relevance,
        icon=":material/trending_up:",
        border=True,
    )
    insight_metrics[1].metric(
        "Skills detected",
        len(detected_skills),
        icon=":material/psychology:",
        border=True,
    )
    insight_metrics[2].metric(
        "ATS match score",
        ats_score,
        icon=":material/analytics:",
        border=True,
    )

    if recommendations:
        if top_recommendation:
            st.caption(
                f"Top recommended role: {top_recommendation['job_title']}. "
                "Relevance indicators are comparisons, not hiring probabilities."
            )

        top_recommendations = recommendations[:5]
        recommendation_chart = pd.DataFrame(
            [
                {
                    "Role": item["job_title"],
                    "Relevance indicator": item["relevance_score"],
                }
                for item in top_recommendations
            ]
        )
        recommendation_columns = st.columns([1.5, 1], gap="large")
        with recommendation_columns[0]:
            with st.container(border=True):
                st.subheader("Top role matches")
                st.echarts_chart(
                    {
                        "tooltip": {
                            "trigger": "axis",
                            "axisPointer": {"type": "shadow"},
                        },
                        "grid": {
                            "left": 8,
                            "right": 36,
                            "top": 12,
                            "bottom": 8,
                            "containLabel": True,
                        },
                        "dataset": {"source": recommendation_chart},
                        "xAxis": {
                            "type": "value",
                            "min": 0,
                            "max": 100,
                            "axisLabel": {"formatter": "{value}%"},
                        },
                        "yAxis": {
                            "type": "category",
                            "inverse": True,
                            "axisLabel": {
                                "width": 170,
                                "overflow": "truncate",
                            },
                        },
                        "series": [
                            {
                                "type": "bar",
                                "encode": {
                                    "x": "Relevance indicator",
                                    "y": "Role",
                                },
                                "label": {
                                    "show": True,
                                    "position": "right",
                                    "formatter": "{c}%",
                                },
                            }
                        ],
                    },
                    height=320,
                    alt="Top recommended sample roles ranked by resume relevance indicator",
                )

        skill_categories = (
            dict(
                zip(
                    skills["skill"].astype(str),
                    skills["category"].astype(str),
                )
            )
            if "category" in skills.columns
            else {}
        )
        priority_gaps = summarize_skill_gaps(
            top_recommendations,
            skill_categories,
        )[:5]
        with recommendation_columns[1]:
            with st.container(border=True):
                st.subheader("Priority skills to explore")
                if priority_gaps:
                    gap_frame = pd.DataFrame(priority_gaps).rename(
                        columns={
                            "skill": "Skill",
                            "category": "Category",
                            "role_count": "Roles requesting it",
                            "roles": "Recommended roles",
                        }
                    )
                    st.dataframe(
                        gap_frame[
                            [
                                "Skill",
                                "Category",
                                "Roles requesting it",
                                "Recommended roles",
                            ]
                        ],
                        width="stretch",
                        hide_index=True,
                        alt="Highest-priority skills not detected in the resume",
                    )
                else:
                    st.success("No skill gaps were found in the top role matches.")
    elif not resume_analysis:
        st.info(
            "Run a resume match in Career workspace to see recommended roles and "
            "personalized skill priorities here."
        )
    else:
        st.info("No sample roles were available for the current resume analysis.")

    if ats_analysis:
        st.subheader("ATS review snapshot")
        with st.container(border=True):
            ats_columns = st.columns(2)
            ats_columns[0].markdown(
                "**Skills matched**  \n"
                + (", ".join(ats_analysis.get("matched_skills", [])) or "None")
            )
            ats_columns[1].markdown(
                "**Skills to review**  \n"
                + (", ".join(ats_analysis.get("missing_skills", [])) or "None")
            )

    st.info(
        "Resume and ATS analyses are kept in your current session only. They are "
        "not saved to the user database."
    )
    st.stop()

if workspace_page == "User database":
    st.title("User database", icon=":material/database:")
    st.caption(
        "Read-only account directory. Passwords and password hashes are never displayed."
    )
    users = get_user_directory()
    st.metric("Registered accounts", len(users), icon=":material/group:", border=True)

    if users:
        search_column, role_column = st.columns([1.5, 1], gap="medium")
        with search_column:
            user_query = st.text_input(
                "Search by name or email",
                type="search",
                key="user_directory_search",
            ).strip()
        roles = sorted({str(user["role"]) for user in users})
        with role_column:
            selected_role = st.selectbox(
                "Filter by role",
                options=["All roles", *roles],
                key="user_directory_role",
            )

        user_frame = pd.DataFrame(users)
        if user_query:
            matches = (
                user_frame["name"].astype(str).str.contains(
                    user_query, case=False, regex=False
                )
                | user_frame["email"].astype(str).str.contains(
                    user_query, case=False, regex=False
                )
            )
            user_frame = user_frame.loc[matches]
        if selected_role != "All roles":
            user_frame = user_frame.loc[user_frame["role"].eq(selected_role)]

        user_frame = user_frame.rename(
            columns={
                "id": "Account ID",
                "name": "Name",
                "email": "Email",
                "role": "Role",
                "status": "Status",
                "created_at": "Created",
                "last_login": "Last login",
            }
        )
        st.caption(f"Showing {len(user_frame)} of {len(users)} accounts")
        st.dataframe(
            user_frame,
            width="stretch",
            hide_index=True,
            alt="Registered user accounts with role, status, and login dates",
        )
    else:
        st.info("There are no registered accounts to display.")
    st.stop()

st.markdown(
    """
    <section class="hero">
      <p class="hero-kicker">Career Atlas · Resume intelligence</p>
      <h1>Make your next career move with clarity.</h1>
      <p class="hero-copy">
        Explore roles that connect with your experience, understand the skills
        behind each match, and find practical areas to grow.
      </p>
    </section>
    """,
    unsafe_allow_html=True,
)

job_skill_lists = jobs["required_skills"].fillna("").astype(str).map(
    lambda value: [skill.strip() for skill in value.split(";") if skill.strip()]
)
metric_columns = st.columns(3)
metric_columns[0].metric(
    "Roles",
    len(jobs),
    icon=":material/work:",
    border=True,
)
metric_columns[1].metric(
    "Skills",
    len(skill_options),
    icon=":material/psychology:",
    border=True,
)
metric_columns[2].metric(
    "Groups",
    category_count,
    icon=":material/category:",
    border=True,
)

resume_tab, overview_tab, roles_tab, skills_tab = st.tabs(
    [    "Resume match", "Overview", "Explore roles", "Skills library"]
)

with resume_tab:
    st.subheader("Start with your resume")
    st.markdown(
        '<p class="section-note">We’ll identify catalog skills, compare your experience '
        "with the sample roles, and show how each recommendation was matched.</p>",
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        upload_column, settings_column = st.columns([1.55, 1], gap="large")
        with upload_column:
            uploaded_file = st.file_uploader(
                "Upload your resume",
                type=["pdf", "docx"],
                help="Maximum 10 MB. PDFs must contain selectable text; scanned-image PDFs are not supported yet.",
            )
        with settings_column:
            recommendation_limit = st.slider(
                "Roles to compare",
                min_value=3,
                max_value=10,
                value=5,
                help="Choose how many of the highest-ranked sample roles to display.",
            )
            st.markdown("**What you’ll receive**")
            st.caption("Ranked roles · matched skills · skills to explore")

    st.caption(
        "Privacy: your resume is processed locally in memory and isn’t saved or sent to an external service."
    )
    if uploaded_file is None:
        st.session_state.pop("resume_analysis", None)
        st.session_state.pop("resume_analysis_signature", None)
        st.caption("Upload a resume above to begin your analysis.")
    else:
        if uploaded_file.size > 10 * 1024 * 1024:
            st.error("This file is larger than 10 MB. Please upload a smaller resume.")
        else:
            resume_bytes = uploaded_file.getvalue()
            signature_source = uploaded_file.name.encode("utf-8") + b"\0" + resume_bytes
            upload_signature = hashlib.sha256(signature_source).hexdigest()
            if st.session_state.get("resume_analysis_signature") != upload_signature:
                st.session_state.pop("resume_analysis", None)
                st.session_state["resume_analysis_signature"] = upload_signature

            if st.button("Analyze resume", type="primary"):
                try:
                    original_text, normalized_text = parse_resume(
                        uploaded_file.name,
                        resume_bytes,
                    )
                    detected_skills = extract_skills(normalized_text, skill_options)
                    recommendations = rank_jobs(
                        normalized_text,
                        detected_skills,
                        jobs,
                    )
                    st.session_state["resume_analysis"] = {
                        "filename": uploaded_file.name,
                        "original_text": original_text,
                        "normalized_text": normalized_text,
                        "detected_skills": detected_skills,
                        "recommendations": recommendations,
                    }
                except ResumeParsingError as exc:
                    st.error(str(exc))
                except ValueError as exc:
                    st.error(f"Could not analyze the resume: {exc}")

        analysis = st.session_state.get("resume_analysis")
        if analysis:
            recommendations = analysis["recommendations"][:recommendation_limit]
            detected_skills = analysis["detected_skills"]
            skill_categories = (
                dict(
                    zip(
                        skills["skill"].astype(str),
                        skills["category"].astype(str),
                    )
                )
                if "category" in skills.columns
                else {}
            )
            skill_gaps = summarize_skill_gaps(recommendations, skill_categories)
            top_score = (
                recommendations[0]["relevance_score"] if recommendations else 0.0
            )

            st.markdown(f"#### Results for {analysis['filename']}")
            result_metrics = st.columns(3)
            result_metrics[0].metric("Skills detected", len(detected_skills))
            result_metrics[1].metric("Roles compared", len(jobs))
            result_metrics[2].metric("Top relevance indicator", f"{top_score:.1f}%")
            st.caption(
                "The relevance indicator combines TF-IDF text similarity and skill overlap. "
                "It is not a probability of being hired."
            )
            with st.expander("How recommendations are ranked"):
                st.markdown(
                    "- **Text similarity:** TF-IDF and cosine similarity compare your resume "
                    "with role titles, descriptions, and required skills.\n"
                    "- **Skill overlap:** detected catalog skills are compared with each role's "
                    "requirements.\n"
                    "- When skills are detected, the indicator combines 75% text similarity "
                    "and 25% skill coverage. If no catalog skills are detected, it uses text "
                    "similarity only."
                )

            if detected_skills:
                st.markdown("**Skills found in your resume**")
                st.write(" · ".join(detected_skills))
            else:
                st.warning(
                    "No skills from the current vocabulary were detected. Results use "
                    "text similarity only; review your resume wording and the skill library."
                )

            st.subheader("Recommended sample roles")
            if not recommendations:
                st.warning("There are no sample roles to compare.")
            else:
                for row_start in range(0, len(recommendations), 2):
                    result_columns = st.columns(2, gap="medium")
                    for column, recommendation in zip(
                        result_columns,
                        recommendations[row_start : row_start + 2],
                    ):
                        with column:
                            with st.container(border=True):
                                st.markdown(f"#### {recommendation['job_title']}")
                                st.caption(
                                    f"Relevance indicator · "
                                    f"{recommendation['relevance_score']:.1f}%"
                                )
                                st.progress(
                                    min(
                                        max(
                                            recommendation["relevance_score"] / 100,
                                            0.0,
                                        ),
                                        1.0,
                                    )
                                )
                                st.write(recommendation["job_description"])
                                st.markdown(
                                    "**Matching skills:** "
                                    + (
                                        " · ".join(recommendation["matched_skills"])
                                        or "None detected"
                                    )
                                )
                                st.markdown(
                                    "**Not detected:** "
                                    + (
                                        " · ".join(recommendation["missing_skills"])
                                        or "No listed gaps"
                                    )
                                )

            st.subheader("Skill gap analysis")
            st.caption(
                "These are required skills not detected in the resume, grouped across "
                "the roles shown. Review them manually; extraction can miss synonyms."
            )
            if skill_gaps:
                gaps_frame = pd.DataFrame(skill_gaps).rename(
                    columns={
                        "skill": "Skill to explore",
                        "category": "Category",
                        "role_count": "Roles requesting it",
                        "roles": "Recommended roles",
                    }
                )
                st.dataframe(
                    gaps_frame[
                        ["Skill to explore", "Category", "Roles requesting it", "Recommended roles"]
                    ],
                    width="stretch",
                    hide_index=True,
                    alt="Skills not detected in the resume, grouped by category and recommended role",
                )
            else:
                st.success("No skill gaps were found across the roles shown.")

            if recommendations:
                report = pd.DataFrame(
                    [
                        {
                            "Job title": item["job_title"],
                            "Relevance indicator (%)": item["relevance_score"],
                            "Matching skills": ", ".join(item["matched_skills"]),
                            "Skills not detected": ", ".join(item["missing_skills"]),
                        }
                        for item in recommendations
                    ]
                )
                st.download_button(
                    "Download recommendation report",
                    data=report.to_csv(index=False).encode("utf-8"),
                    file_name="career_atlas_recommendations.csv",
                    mime="text/csv",
                )

            with st.expander("Review extracted resume text"):
                st.text_area(
                    "Extracted text",
                    value=analysis["original_text"],
                    height=200,
                    disabled=True,
                )
                st.text_area(
                    "Normalized text used for matching",
                    value=analysis["normalized_text"],
                    height=200,
                    disabled=True,
                )

with overview_tab:
    chart_column, snapshot_column = st.columns([1.5, 1], gap="large")
    with chart_column:
        st.subheader("Most requested skills")
        st.markdown(
            '<p class="section-note">Skills mentioned most often across the sample roles.</p>',
            unsafe_allow_html=True,
        )
        skill_frequency = pd.Series(
            [skill for required in job_skill_lists for skill in required],
            dtype="string",
        ).value_counts().head(10)
        if skill_frequency.empty:
            st.info("There are no required skills to chart yet.")
        else:
            chart_data = skill_frequency.rename_axis("Skill").rename("Roles").to_frame()
            st.bar_chart(
                chart_data,
                height=330,
                color="#21877e",
                alt="Most frequently required skills across sample roles",
            )

    with snapshot_column:
        st.subheader("Dataset at a glance")
        st.markdown(
            '<p class="section-note">A compact view of the data powering this prototype.</p>',
            unsafe_allow_html=True,
        )
        st.write(f"**{len(jobs)}** sample roles are ready to explore.")
        st.write(f"**{len(skill_options)}** skills are available to explore.")
        st.info("Use the Explore roles tab to search titles and filter by required skills.")
        st.caption(
            "The records are synthetic examples—not live vacancies. Resume relevance "
            "indicators are not hiring probabilities."
        )

    with st.expander("View the source datasets"):
        st.markdown("**Sample job roles**")
        st.dataframe(
            jobs,
            width="stretch",
            hide_index=True,
            alt="Sample job roles with descriptions and required skills",
        )
        st.markdown("**Skill vocabulary**")
        st.dataframe(
            skills,
            width="stretch",
            hide_index=True,
            alt="Skills included in the recommendation vocabulary",
        )

with roles_tab:
    st.subheader("Explore sample roles")
    st.markdown(
        '<p class="section-note">Narrow the sample role list by title, description, '
        "or required skills.</p>",
        unsafe_allow_html=True,
    )

    filter_columns = st.columns([1.15, 1.6], gap="medium")
    with filter_columns[0]:
        role_query = st.text_input(
            "Search roles",
            placeholder="e.g. data analyst",
            key="role_search",
        ).strip()
    with filter_columns[1]:
        selected_skills = st.multiselect(
            "Required skills",
            options=skill_options,
            help="A role is shown only when it requires every selected skill.",
            key="role_skill_filter",
        )

    filtered_jobs = jobs.copy()
    if role_query:
        text_matches = (
            filtered_jobs["job_title"].fillna("").astype(str).str.contains(
                role_query, case=False, regex=False
            )
            | filtered_jobs["job_description"].fillna("").astype(str).str.contains(
                role_query, case=False, regex=False
            )
        )
        filtered_jobs = filtered_jobs.loc[text_matches]

    if selected_skills:
        selected_skill_keys = {skill.casefold() for skill in selected_skills}
        skill_matches = job_skill_lists.map(
            lambda required: selected_skill_keys.issubset(
                {skill.casefold() for skill in required}
            )
        )
        filtered_jobs = filtered_jobs.loc[skill_matches]

    st.caption(f"Showing {len(filtered_jobs)} of {len(jobs)} roles")

    if filtered_jobs.empty:
        st.warning("No roles match those filters. Try a broader search or fewer skills.")
    else:
        role_rows = list(filtered_jobs.iterrows())
        for row_start in range(0, len(role_rows), 2):
            role_columns = st.columns(2, gap="medium")
            for column, (row_index, role) in zip(
                role_columns, role_rows[row_start : row_start + 2]
            ):
                with column:
                    with st.container(border=True):
                        st.markdown(f"#### {role['job_title']}")
                        st.caption(f"Sample role · ID {role['job_id']}")
                        st.write(role["job_description"])
                        role_skills = job_skill_lists.loc[row_index]
                        st.markdown("**Key skills**")
                        st.caption(" · ".join(role_skills))

with skills_tab:
    st.subheader("Browse the skills library")
    st.markdown(
        '<p class="section-note">Explore the vocabulary used across the sample job dataset.</p>',
        unsafe_allow_html=True,
    )
    if "category" in skills.columns:
        categories = sorted(skills["category"].dropna().astype(str).unique())
        selected_categories = st.multiselect(
            "Filter by category",
            options=categories,
            placeholder="All categories",
        )
        visible_skills = skills
        if selected_categories:
            visible_skills = skills.loc[skills["category"].isin(selected_categories)]
        category_counts = (
            visible_skills.groupby("category", dropna=False)
            .size()
            .rename("Skills")
            .sort_values(ascending=False)
        )
        count_column, chart_column = st.columns([1, 1.5], gap="large")
        with count_column:
            st.metric("Skills shown", len(visible_skills))
            st.dataframe(
                visible_skills,
                width="stretch",
                hide_index=True,
                alt="Filtered skills library with categories",
            )
        with chart_column:
            st.markdown("**Skills by category**")
            st.bar_chart(
                category_counts,
                height=350,
                color="#21877e",
                alt="Number of skills available in each category",
            )
    else:
        st.dataframe(
            skills,
            width="stretch",
            hide_index=True,
            alt="Skills available in the recommendation vocabulary",
        )

import re
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def clean_text(text):
    """Convert text to lowercase and normalize whitespace."""
    text = str(text or "").lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def load_skills():
    """Return recognized skills from the combined skills catalog."""
    return skill_options


def find_terms(text, terms):
    """Find whole-word or whole-phrase matches, allowing spacing variants."""
    text = clean_text(text)
    found = []

    for term in terms:
        term = str(term).strip()
        if not term:
            continue

        term_pattern = re.escape(term.lower())
        term_pattern = term_pattern.replace(r"\ ", r"[\s-]+")
        term_pattern = term_pattern.replace(r"\-", r"[\s-]+")
        pattern = r"(?<!\w)" + term_pattern + r"(?!\w)"

        if re.search(pattern, text):
            found.append(term)

    return sorted(set(found), key=str.lower)


def extract_job_keywords(job_description, limit=25):
    """
    Extract useful individual keywords from a job description.
    Common words such as 'the' and 'and' are excluded.
    """
    text = clean_text(job_description)

    common_words = {
        "the", "and", "for", "with", "you", "your", "our",
        "are", "will", "this", "that", "from", "have",
        "has", "who", "what", "when", "where", "how",
        "job", "role", "work", "working", "team", "candidate",
        "required", "requirements", "preferred", "responsibilities",
        "experience", "ability", "skills", "years", "using",
        "including", "strong", "good", "excellent", "must",
        "should", "can", "able", "across", "within"
    }

    words = re.findall(r"[a-z][a-z0-9+#.-]{2,}", text)

    counts = Counter(
        word for word in words
        if word not in common_words and not word.isdigit()
    )

    return [item[0] for item in counts.most_common(limit)]


def calculate_similarity(resume_text, job_description):
    """
    Calculate text similarity using TF-IDF and cosine similarity.
    Returns a percentage from 0 to 100.
    """
    documents = [
        clean_text(resume_text),
        clean_text(job_description)
    ]

    if not all(documents):
        return 0.0

    try:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english"
        )

        vectors = vectorizer.fit_transform(documents)
        similarity = cosine_similarity(
            vectors[0:1], vectors[1:2]
        )[0][0]

        return round(float(similarity) * 100, 2)

    except ValueError:
        # For example, both texts may contain no usable words.
        return 0.0


def check_resume_sections(resume_text):
    """Check whether common resume sections are present."""
    text = clean_text(resume_text)

    section_patterns = {
        "Education": r"\b(education|academic background|qualification)\b",
        "Skills": r"\b(technical skills|skills|key skills|core competencies)\b",
        "Projects": r"\b(projects|personal projects|academic projects)\b",
        "Experience": r"\b(work experience|professional experience|employment history|internship)\b",
        "Certifications": r"\b(certifications|certificates|licenses)\b",
        "Summary": r"\b(summary|profile|career objective|professional summary)\b"
    }

    detected = []

    for section, pattern in section_patterns.items():
        if re.search(pattern, text):
            detected.append(section)

    return detected


def check_contact_information(resume_text):
    """Check whether an email address and phone number are present."""
    email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    phone_pattern = r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)"

    email_found = bool(re.search(email_pattern, resume_text))
    phone_found = bool(re.search(phone_pattern, resume_text))

    return {
        "email_found": email_found,
        "phone_found": phone_found
    }


def calculate_ats_score(
    skill_match,
    keyword_match,
    similarity,
    structure_score
):
    """
    Project-defined score:
    Skills: 40%, keywords: 25%,
    text similarity: 20%, structure: 15%.
    """
    score = (
        skill_match * 0.40
        + keyword_match * 0.25
        + similarity * 0.20
        + structure_score * 0.15
    )

    return round(score, 2)


def analyze_resume(resume_text, job_description):
    """
    Run the complete ATS analysis.

    Parameters:
        resume_text: Text extracted from the uploaded resume.
        job_description: Text pasted by the user.

    Returns:
        A dictionary containing scores, matched terms,
        missing terms, and improvement suggestions.
    """
    resume_text = str(resume_text or "").strip()
    job_description = str(job_description or "").strip()

    if not resume_text:
        raise ValueError("The resume text is empty.")

    if not job_description:
        raise ValueError("Please enter a job description.")

    # 1. Load skills and identify skills in both documents.
    all_skills = load_skills()

    resume_skills = find_terms(resume_text, all_skills)
    job_skills = find_terms(job_description, all_skills)

    matched_skills = sorted(
        set(resume_skills).intersection(job_skills),
        key=str.lower
    )

    missing_skills = sorted(
        set(job_skills).difference(resume_skills),
        key=str.lower
    )

    if job_skills:
        skill_match = (
            len(matched_skills) / len(job_skills)
        ) * 100
    else:
        skill_match = 0.0

    # 2. Identify job-description keywords.
    job_keywords = extract_job_keywords(job_description)

    matched_keywords = find_terms(resume_text, job_keywords)

    if job_keywords:
        keyword_match = (
            len(matched_keywords) / len(job_keywords)
        ) * 100
    else:
        keyword_match = 0.0

    missing_keywords = sorted(
        set(job_keywords).difference(matched_keywords),
        key=str.lower
    )

    # 3. Calculate TF-IDF text similarity.
    similarity = calculate_similarity(
        resume_text,
        job_description
    )

    # 4. Check resume sections and contact details.
    detected_sections = check_resume_sections(resume_text)
    contact_info = check_contact_information(resume_text)

    expected_sections = 6
    structure_score = (
        len(detected_sections) / expected_sections
    ) * 100

    # 5. Calculate overall project ATS score.
    overall_score = calculate_ats_score(
        skill_match,
        keyword_match,
        similarity,
        structure_score
    )

    # 6. Generate suggestions based on the results.
    suggestions = []

    if not contact_info["email_found"]:
        suggestions.append(
            "Add a clearly written professional email address."
        )

    if not contact_info["phone_found"]:
        suggestions.append(
            "Add a contact phone number."
        )

    for section in [
        "Education", "Skills", "Projects",
        "Experience", "Certifications", "Summary"
    ]:
        if section not in detected_sections:
            suggestions.append(
                f"Consider adding a clearly labelled {section} section "
                "if it is relevant to your background."
            )

    if missing_skills:
        suggestions.append(
            "Review the missing job skills. Add them only if you "
            "genuinely have those skills or relevant experience."
        )

    if missing_keywords:
        suggestions.append(
            "Review the job-description keywords and naturally include "
            "relevant ones where they accurately describe your experience."
        )

    if len(resume_text.split()) < 100:
        suggestions.append(
            "Your extracted resume text is quite short. Check whether "
            "all relevant resume content was extracted successfully."
        )

    if not suggestions:
        suggestions.append(
            "Your resume covers the checks in this analyzer. "
            "Review it for accuracy and tailor it to the specific role."
        )

    # 7. Return all results to Streamlit.
    return {
        "overall_score": overall_score,
        "skill_match": round(skill_match, 2),
        "keyword_match": round(keyword_match, 2),
        "similarity": similarity,
        "structure_score": round(structure_score, 2),
        "resume_skills": resume_skills,
        "job_skills": job_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "job_keywords": job_keywords,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "detected_sections": detected_sections,
        "contact_info": contact_info,
        "suggestions": suggestions
    }

# ==========================================
# ATS RESUME ANALYZER
# ==========================================

st.header("ATS resume analyzer")

st.markdown(
    '<p class="section-note">Compare a resume with a specific job description '
    "and review the skills, keywords, and resume sections that shape the match.</p>",
    unsafe_allow_html=True,
)

with st.container(border=True):
    ats_input_columns = st.columns([1, 1.4], gap="large")
    with ats_input_columns[0]:
        uploaded_file = st.file_uploader(
            "Upload your resume",
            type=["pdf", "docx"],
            key="ats_resume_upload",
            help="PDF and DOCX files are supported, up to 10 MB.",
        )
    with ats_input_columns[1]:
        job_description = st.text_area(
            "Paste the job description",
            height=220,
            placeholder="Include the role responsibilities and required qualifications.",
            key="ats_job_description",
        )

    analyze_ats = st.button(
        "Analyze resume",
        type="primary",
        icon=":material/analytics:",
        key="analyze_ats_resume",
    )

if analyze_ats:
    st.session_state.pop("ats_result", None)

    if uploaded_file is None:
        st.error("Please upload your resume first.")

    elif not job_description.strip():
        st.error("Please enter the job description.")

    else:
        try:
            # Step 1: Extract text from the uploaded resume.
            original_text, resume_text = parse_resume(
                uploaded_file.name,
                uploaded_file.getvalue(),
            )

            if not resume_text or not resume_text.strip():
                st.error(
                    "No readable text was extracted. "
                    "Please check your PDF or DOCX file."
                )

            else:
                # Step 2: Run the ATS analysis.
                with st.spinner("Analyzing your resume..."):
                    result = analyze_resume(
                        resume_text,
                        job_description
                    )
                    st.session_state["ats_result"] = result

                # Step 3: Display the overall score.
                st.subheader("ATS analysis result")

                score = result["overall_score"]

                st.metric(
                    label="Overall ATS match score",
                    value=f"{score}/100",
                    icon=":material/track_changes:",
                    border=True,
                )

                st.progress(score / 100)

                # Step 4: Display individual scores.
                st.subheader("Score breakdown")
                score_columns = st.columns(4, gap="medium")
                score_columns[0].metric(
                    "Skill match",
                    f'{result["skill_match"]}%',
                    icon=":material/psychology:",
                    border=True,
                )
                score_columns[1].metric(
                    "Keyword match",
                    f'{result["keyword_match"]}%',
                    icon=":material/key:",
                    border=True,
                )
                score_columns[2].metric(
                    "Text similarity",
                    f'{result["similarity"]}%',
                    icon=":material/compare:",
                    border=True,
                )
                score_columns[3].metric(
                    "Resume structure",
                    f'{result["structure_score"]}%',
                    icon=":material/article:",
                    border=True,
                )

                chart_data = pd.DataFrame(
                    {
                        "Category": [
                            "Skill match",
                            "Keyword match",
                            "Text similarity",
                            "Resume structure",
                        ],
                        "Score": [
                            result["skill_match"] * 0.40,
                            result["keyword_match"] * 0.25,
                            result["similarity"] * 0.20,
                            result["structure_score"] * 0.15,
                        ],
                    }
                )
                st.echarts_chart(
                    {
                        "tooltip": {
                            "trigger": "item",
                            "formatter": "{b}: {c} ATS points",
                        },
                        "legend": {"bottom": 0},
                        "dataset": {"source": chart_data},
                        "series": [
                            {
                                "type": "pie",
                                "radius": ["42%", "72%"],
                                "avoidLabelOverlap": True,
                                "encode": {
                                    "itemName": "Category",
                                    "value": "Score",
                                },
                            }
                        ],
                    },
                    height=320,
                    alt=(
                        "Weighted ATS score contributions: "
                        f"skill match {result['skill_match'] * 0.40:.2f} points, "
                        f"keyword match {result['keyword_match'] * 0.25:.2f} points, "
                        f"text similarity {result['similarity'] * 0.20:.2f} points, "
                        "and resume structure "
                        f"{result['structure_score'] * 0.15:.2f} points."
                    ),
                )
                st.caption(
                    "Each slice shows that category’s weighted contribution "
                    "to the overall ATS score."
                )

                # Step 5: Display skill analysis.
                st.subheader("Skill analysis")
                skill_columns = st.columns(2, gap="medium")
                with skill_columns[0]:
                    st.markdown("**Matched skills**")
                    if result["matched_skills"]:
                        st.success(", ".join(result["matched_skills"]))
                    else:
                        st.info("No matching skills were detected.")
                with skill_columns[1]:
                    st.markdown("**Skills to consider adding**")
                    if result["missing_skills"]:
                        st.warning(", ".join(result["missing_skills"]))
                    else:
                        st.success("All recognized job skills were found in the resume.")

                # Step 6: Display keyword analysis.
                st.subheader("Job keyword analysis")
                keyword_columns = st.columns(2, gap="medium")
                with keyword_columns[0]:
                    st.markdown("**Matched keywords**")
                    st.write(
                        ", ".join(result["matched_keywords"])
                        if result["matched_keywords"]
                        else "No matching keywords detected."
                    )
                with keyword_columns[1]:
                    st.markdown("**Missing keywords**")
                    st.write(
                        ", ".join(result["missing_keywords"])
                        if result["missing_keywords"]
                        else "No missing keywords detected."
                    )

                # Step 7: Display resume sections.
                st.subheader("Resume Section Analysis")

                st.write(
                    "Detected sections:",
                    ", ".join(result["detected_sections"])
                    if result["detected_sections"]
                    else "No standard section headings detected."
                )

                contact = result["contact_info"]

                st.write(
                    "Email detected:",
                    "Yes" if contact["email_found"] else "No"
                )

                st.write(
                    "Phone detected:",
                    "Yes" if contact["phone_found"] else "No"
                )

                # Step 8: Display improvement suggestions.
                st.subheader("Resume Improvement Suggestions")

                for suggestion in result["suggestions"]:
                    st.write(f"- {suggestion}")

                st.caption(
                    "This is an educational ATS-style estimate based "
                    "on text matching and resume structure. Actual ATS "
                    "systems differ, and this score does not predict "
                    "whether an employer will select you."
                )

        except Exception as error:
            st.error(f"Analysis failed: {error}")

# Online learning resource catalogue
LEARNING_RESOURCES = {
    "python": [
        {
            "platform": "Kaggle Learn",
            "course": "Python",
            "url": "https://www.kaggle.com/learn/python",
            "cost": "Free"
        },
        {
            "platform": "freeCodeCamp",
            "course": "Scientific Computing with Python",
            "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/",
            "cost": "Free"
        }
    ],

    "sql": [
        {
            "platform": "SQLBolt",
            "course": "Interactive SQL Lessons",
            "url": "https://sqlbolt.com/",
            "cost": "Free"
        },
        {
            "platform": "Kaggle Learn",
            "course": "Intro to SQL",
            "url": "https://www.kaggle.com/learn/intro-to-sql",
            "cost": "Free"
        }
    ],

    "machine learning": [
        {
            "platform": "Kaggle Learn",
            "course": "Intro to Machine Learning",
            "url": "https://www.kaggle.com/learn/intro-to-machine-learning",
            "cost": "Free"
        },
        {
            "platform": "Google",
            "course": "Machine Learning Crash Course",
            "url": "https://developers.google.com/machine-learning/crash-course",
            "cost": "Free"
        }
    ],

    "power bi": [
        {
            "platform": "Microsoft Learn",
            "course": "Power BI Learning Paths",
            "url": "https://learn.microsoft.com/training/powerplatform/power-bi/",
            "cost": "Free learning materials"
        }
    ],

    "pandas": [
        {
            "platform": "Kaggle Learn",
            "course": "Pandas",
            "url": "https://www.kaggle.com/learn/pandas",
            "cost": "Free"
        }
    ],

    "data visualization": [
        {
            "platform": "Kaggle Learn",
            "course": "Data Visualization",
            "url": "https://www.kaggle.com/learn/data-visualization",
            "cost": "Free"
        }
    ],

    "deep learning": [
        {
            "platform": "fast.ai",
            "course": "Practical Deep Learning",
            "url": "https://course.fast.ai/",
            "cost": "Free"
        }
    ],

    "nlp": [
        {
            "platform": "Hugging Face",
            "course": "NLP Course",
            "url": "https://huggingface.co/learn/nlp-course",
            "cost": "Free"
        }
    ],

    "tableau": [
        {
            "platform": "Tableau",
            "course": "Tableau Learning Resources",
            "url": "https://www.tableau.com/learn/training",
            "cost": "Check individual course terms"
        }
    ],

    "excel": [
        {
            "platform": "Microsoft Learn",
            "course": "Excel Training",
            "url": "https://support.microsoft.com/en-us/excel",
            "cost": "Free learning materials"
        }
    ],

    "statistics": [
        {
            "platform": "Khan Academy",
            "course": "Statistics and Probability",
            "url": "https://www.khanacademy.org/math/statistics-probability",
            "cost": "Free"
        }
    ],
    "scikit learn": [
        {
            "platform": "INRIA scikit-learn MOOC",
            "course": "Machine Learning in Python with scikit-learn",
            "url": "https://inria.github.io/scikit-learn-mooc/",
            "cost": "Free"
        },
        {
            "platform": "scikit-learn User Guide",
            "course": "Official tutorials and learning guide",
            "url": "https://scikit-learn.org/stable/user_guide.html",
            "cost": "Free"
        }
    ],
    "natural language processing": [
        {
            "platform": "Hugging Face",
            "course": "NLP Course",
            "url": "https://huggingface.co/learn/nlp-course",
            "cost": "Free"
        }
    ],
    "numpy": [
        {
            "platform": "NumPy",
            "course": "NumPy Quickstart",
            "url": "https://numpy.org/doc/stable/user/quickstart.html",
            "cost": "Free"
        }
    ],
    "matplotlib": [
        {
            "platform": "Matplotlib",
            "course": "Tutorials",
            "url": "https://matplotlib.org/stable/tutorials/index.html",
            "cost": "Free"
        }
    ],
    "seaborn": [
        {
            "platform": "Seaborn",
            "course": "Statistical data visualization tutorial",
            "url": "https://seaborn.pydata.org/tutorial.html",
            "cost": "Free"
        }
    ],
    "pytorch": [
        {
            "platform": "PyTorch",
            "course": "Official tutorials",
            "url": "https://docs.pytorch.org/tutorials/",
            "cost": "Free"
        }
    ],
    "tensorflow": [
        {
            "platform": "TensorFlow",
            "course": "Tutorials",
            "url": "https://www.tensorflow.org/tutorials",
            "cost": "Free"
        }
    ],
    "opencv": [
        {
            "platform": "OpenCV",
            "course": "Official tutorials",
            "url": "https://docs.opencv.org/4.x/d9/df8/tutorial_root.html",
            "cost": "Free"
        }
    ],
    "computer vision": [
        {
            "platform": "TensorFlow",
            "course": "Image classification tutorial",
            "url": "https://www.tensorflow.org/tutorials/images/classification",
            "cost": "Free"
        }
    ],
    "django": [
        {
            "platform": "Django",
            "course": "Official getting started tutorial",
            "url": "https://docs.djangoproject.com/en/stable/intro/tutorial01/",
            "cost": "Free"
        }
    ],
    "flask": [
        {
            "platform": "Flask",
            "course": "Official tutorial",
            "url": "https://flask.palletsprojects.com/en/stable/tutorial/",
            "cost": "Free"
        }
    ],
    "streamlit": [
        {
            "platform": "Streamlit",
            "course": "Get started",
            "url": "https://docs.streamlit.io/get-started",
            "cost": "Free"
        }
    ],
    "git": [
        {
            "platform": "Git",
            "course": "Pro Git book",
            "url": "https://git-scm.com/book/en/v2",
            "cost": "Free"
        }
    ],
    "github": [
        {
            "platform": "GitHub Skills",
            "course": "Interactive GitHub courses",
            "url": "https://skills.github.com/",
            "cost": "Free"
        }
    ],
    "javascript": [
        {
            "platform": "MDN",
            "course": "JavaScript learning area",
            "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting",
            "cost": "Free"
        }
    ],
    "html": [
        {
            "platform": "MDN",
            "course": "HTML learning area",
            "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content",
            "cost": "Free"
        }
    ],
    "css": [
        {
            "platform": "MDN",
            "course": "CSS styling basics",
            "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics",
            "cost": "Free"
        }
    ],
    "c++": [
        {
            "platform": "LearnCpp.com",
            "course": "C++ tutorials",
            "url": "https://www.learncpp.com/",
            "cost": "Free"
        }
    ],
    "java": [
        {
            "platform": "Oracle",
            "course": "Java tutorials",
            "url": "https://docs.oracle.com/javase/tutorial/",
            "cost": "Free"
        }
    ],
    "mongodb": [
        {
            "platform": "MongoDB University",
            "course": "MongoDB learning paths",
            "url": "https://learn.mongodb.com/",
            "cost": "Free courses available"
        }
    ],
    "mysql": [
        {
            "platform": "MySQL",
            "course": "Official tutorial",
            "url": "https://dev.mysql.com/doc/mysql-tutorial-excerpt/8.0/en/",
            "cost": "Free"
        }
    ],
    "postgresql": [
        {
            "platform": "PostgreSQL",
            "course": "Official SQL tutorial",
            "url": "https://www.postgresql.org/docs/current/tutorial.html",
            "cost": "Free"
        }
    ],
    "aws": [
        {
            "platform": "AWS Skill Builder",
            "course": "AWS learning plans",
            "url": "https://skillbuilder.aws/",
            "cost": "Free and paid options"
        }
    ],
    "azure": [
        {
            "platform": "Microsoft Learn",
            "course": "Azure training",
            "url": "https://learn.microsoft.com/training/azure/",
            "cost": "Free learning materials"
        }
    ],
    "google cloud": [
        {
            "platform": "Google Cloud Skills Boost",
            "course": "Google Cloud training",
            "url": "https://www.cloudskillsboost.google/",
            "cost": "Free and paid options"
        }
    ],
    "docker": [
        {
            "platform": "Docker",
            "course": "Get started",
            "url": "https://docs.docker.com/get-started/",
            "cost": "Free"
        }
    ],
    "apache spark": [
        {
            "platform": "Apache Spark",
            "course": "Quick start guide",
            "url": "https://spark.apache.org/docs/latest/quick-start.html",
            "cost": "Free"
        }
    ],
    "spark": [
        {
            "platform": "Apache Spark",
            "course": "Quick start guide",
            "url": "https://spark.apache.org/docs/latest/quick-start.html",
            "cost": "Free"
        }
    ],
    "hadoop": [
        {
            "platform": "Apache Hadoop",
            "course": "Single-node cluster tutorial",
            "url": "https://hadoop.apache.org/docs/stable/hadoop-project-dist/hadoop-common/SingleCluster.html",
            "cost": "Free"
        }
    ],
    "data cleaning": [
        {
            "platform": "Kaggle Learn",
            "course": "Data Cleaning",
            "url": "https://www.kaggle.com/learn/data-cleaning",
            "cost": "Free"
        }
    ],
    "r programming": [
        {
            "platform": "swirl",
            "course": "Learn R in R",
            "url": "https://swirlstats.com/",
            "cost": "Free"
        }
    ]
}


def get_learning_resources(missing_skills):
    """Return online learning resources for missing skills."""

    recommendations = {}

    for skill in missing_skills:
        skill_key = " ".join(skill.casefold().replace("-", " ").split())
        if skill_key == "sckit learn":
            skill_key = "scikit learn"

        resources = LEARNING_RESOURCES.get(skill_key)
        if not resources:
            resources = [
                {
                    "platform": "Coursera",
                    "course": f"Browse courses for {skill}",
                    "url": "https://www.coursera.org/search?"
                    + urlencode({"query": skill}),
                    "cost": "Course availability and pricing vary"
                }
            ]

        recommendations[skill] = resources

    return recommendations


# ==========================================
# MISSING SKILLS LEARNING RECOMMENDATIONS
# ==========================================

analysis_result = st.session_state.get("ats_result")
if analysis_result is not None:
    st.divider()
    st.header("🎓 Learn your missing skills")

    missing_skills = analysis_result["missing_skills"]
    job_skills = analysis_result["job_skills"]
    if job_skills:
        st.caption(
            "Recognized skills in the job description: "
            + ", ".join(job_skills)
        )
    else:
        st.info(
            "No catalog skills were recognized in the pasted job description. "
            "Choose a sample role below to see its missing skills and course links."
        )
        sample_job_titles = jobs["job_title"].dropna().astype(str).unique().tolist()
        selected_job_title = st.selectbox(
            "Choose a sample job role",
            options=sample_job_titles,
            key="learning_sample_job",
        )
        selected_job = jobs.loc[
            jobs["job_title"].astype(str).eq(selected_job_title)
        ].iloc[0]
        required_value = selected_job["required_skills"]
        required_skills = (
            []
            if pd.isna(required_value)
            else [
                skill.strip()
                for skill in str(required_value).split(";")
                if skill.strip()
            ]
        )
        resume_skill_keys = {
            skill.casefold() for skill in analysis_result["resume_skills"]
        }
        missing_skills = [
            skill
            for skill in required_skills
            if skill.casefold() not in resume_skill_keys
        ]
        job_skills = required_skills
        st.caption(f"Required skills for the selected sample role: {selected_job_title}")

    if missing_skills:
        st.info("The following skills were identified as missing from your resume.")
        st.caption("Select a course link to open its learning website.")
        learning_resources = get_learning_resources(missing_skills)

        for skill, resources in learning_resources.items():
            skill_key = " ".join(skill.casefold().replace("-", " ").split())
            skill_slug = "_".join(
                character if character.isalnum() else "_"
                for character in skill_key
            )
            with st.container(border=True):
                st.markdown(f"**{skill}**")
                for resource_index, resource in enumerate(resources):
                    st.markdown(f"**{resource['platform']}**")
                    st.caption(f"{resource['course']} · {resource['cost']}")
                    st.link_button(
                        f"Open {resource['platform']} website",
                        resource["url"],
                        key=f"learning_{skill_slug}_{resource_index}",
                    )
    elif job_skills:
        st.success(
            "All recognized required skills for this job were detected in the resume."
        )

    st.divider()
    st.header("🏫 Find offline training institutes")
    city = st.text_input(
        "Enter your city",
        placeholder="Example: Hyderabad",
        key="institute_city",
    ).strip()

    if city:
        skills_query = ", ".join(missing_skills)
        institute_query = (
            f"offline training institutes for {skills_query} in {city}"
            if skills_query
            else f"offline training institutes in {city}"
        )
        maps_url = (
            "https://www.google.com/maps/search/?"
            + urlencode({"api": "1", "query": institute_query})
        )
        st.link_button(
            "Search local institutes on Google Maps",
            maps_url,
            key="google_maps_institutes",
        )
        st.caption(
            "Google Maps shows live results; ranking and result count can vary, "
            "so this is not a fixed, verified top-10 list. Review course details "
            "and addresses before visiting. The search sends only the city and "
            "missing-skill terms to Google, not your resume."
        )

st.divider()
st.caption(
    "Career Atlas · Sample data is synthetic and is not a live job feed. "
    "Resume match indicators are not hiring probabilities."
)

