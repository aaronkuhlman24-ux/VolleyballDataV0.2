import os
import sqlite3
import urllib.request
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="NCAA & Pro Volleyball Analytics",
    page_icon="🏐",
    layout="wide",
    initial_sidebar_state="collapsed"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "volleyball_stats_v2.db")

# Leave blank while testing locally so app2.py reads your local volleyball_stats_v2.db;
# paste your GitHub Release asset URL here before pushing to Streamlit Cloud.
REMOTE_DB_URL = "https://github.com/aaronkuhlman24-ux/VolleyballDataV0.2/releases/download/aaronkuhlman24-ux/volleyball_stats_v2.db"

st.markdown("""
<style>
    .player-card {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        color: #F8FAFC;
        padding: 1.4rem 1.8rem;
        border-radius: 12px;
        margin-bottom: 0.75rem;
        border-left: 6px solid #38BDF8;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);
    }
    .player-card h2 {
        margin: 0 0 0.35rem 0;
        color: #FFFFFF;
        font-size: 1.75rem;
        letter-spacing: -0.02em;
    }
    .player-meta {
        color: #CBD5E1;
        font-size: 0.95rem;
        margin-bottom: 0.2rem;
    }
    .bio-strip {
        background-color: #0B1120;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 0.65rem 1rem;
        margin-top: 0.65rem;
        color: #E2E8F0;
        font-size: 0.88rem;
    }
    .badge {
        display: inline-block;
        background-color: #1E3A8A;
        color: #DBEAFE;
        padding: 0.15rem 0.6rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 0.4rem;
        border: 1px solid #3B82F6;
    }
    .badge-status {
        background-color: #065F46;
        color: #D1FAE5;
        border: 1px solid #10B981;
    }
    .source-legend {
        background-color: #F1F5F9;
        border: 1px solid #CBD5E1;
        border-radius: 8px;
        padding: 0.45rem 0.85rem;
        margin-bottom: 0.85rem;
        font-size: 0.86rem;
        color: #1E293B;
    }
</style>
""", unsafe_allow_html=True)

STAT_HELP = {
    "overall_ke": "Kills minus attack errors, divided by total attack attempts.",
    "overall_wke": "Actual kill efficiency minus expected kill efficiency based on incoming pass quality.",
    "wKE_plus": "League-adjusted weighted kill efficiency scaled so 100 equals the seasonal positional average.",
    "ke_on_perf_pass": "Kill efficiency on attacks following a perfect (#) pass or dig.",
    "ke_on_pos_pass": "Kill efficiency on attacks following a positive (+) pass or dig.",
    "ke_on_med_pass": "Kill efficiency on attacks following a medium (!) pass or dig.",
    "ke_on_poor_pass": "Kill efficiency on attacks following a poor (- or /) out-of-system pass.",
    "fbso_wke": "Weighted kill efficiency during First-Ball Side-Out (off serve receive) rallies.",
    "trans_wke": "Weighted kill efficiency during Transition rallies (after a dig or freeball).",
    "ace_rate": "Service aces divided by total serves attempted.",
    "serve_error_rate": "Service errors divided by total serves attempted.",
    "xBP": "Expected Break Point value per serve based on aces, errors, and forced opponent pass ratings.",
    "xBP_plus": "League-adjusted Expected Break Point value scaled so 100 equals the seasonal positional average.",
    "jump_serve_pct": "Share of total serves hit as a Jump Topspin serve (from .dvw/PBP).",
    "jump_float_pct": "Share of total serves hit as a Jump Float serve (from .dvw/PBP).",
    "standing_serve_pct": "Share of total serves hit as a Standing serve (from .dvw/PBP).",
    "reception_rating_0_3": "Average serve-receive pass rating on a 0-to-3 scale (#=3, +=2, !=1, -//=0).",
    "rec_perf_rate": "Percentage of serve-receive attempts rated as perfect (3-point pass).",
    "rec_pos_rate": "Percentage of serve-receive attempts rated as positive (2-point pass).",
    "rec_med_rate": "Percentage of serve-receive attempts rated as medium (1-point pass).",
    "rec_poor_rate": "Percentage of serve-receive attempts resulting in an overpass or error (0-point pass).",
    "dig_rating_0_3": "Average dig control rating on a 0-to-3 scale (#=3, +=2, !=1, -//=0).",
    "freeball_rating_0_3": "Average freeball pass rating on a 0-to-3 scale (#=3, +=2, !=1, -//=0).",
    "blocks_per_set": "Total solo and assisted stuff blocks divided by sets played.",
    "APAA": "Attacking Points Above Average relative to positional baseline.",
    "PPAA": "Passing & Defensive Points Above Average relative to positional baseline.",
    "ServePAA": "Serving Points Above Average relative to positional baseline.",
    "BPAA": "Blocking Points Above Average relative to positional baseline.",
    "SetPAA": "Setting Points Above Average relative to positional baseline.",
    "Total_PAA": "Cumulative Points Above Average across all volleyball skill phases.",
    "proj_overall_ke": "Projected kill efficiency.",
    "proj_overall_wke": "Projected weighted kill efficiency.",
    "proj_wke_plus": "Projected league-adjusted wKE+ (100 = positional average).",
    "proj_xBP": "Projected Expected Break Points per serve.",
    "proj_xbp_plus": "Projected league-adjusted xBP+ (100 = positional average).",
    "proj_reception_rating_0_3": "Projected serve-receive pass rating (0–3 scale).",
    "proj_dig_rating_0_3": "Projected dig control rating (0–3 scale).",
    "proj_freeball_rating_0_3": "Projected freeball pass rating (0–3 scale).",
    "proj_blocks_per_set": "Projected stuff blocks per set.",
    "proj_total_paa": "Projected cumulative Points Above Average.",
}

DISPLAY_LABELS = {
    "season": "Season",
    "Source": "Source",
    "team": "Team",
    "league": "League",
    "year": "Year",
    "year_in_school": "Year",
    "position": "Pos",
    "sets_played": "Sets Played",
    "overall_ke": "KE",
    "wKE_plus": "wKE+",
    "serves_total": "Serves",
    "aces": "Aces",
    "serve_errors": "Service Errors",
    "xBP_plus": "xBP+",
    "reception_rating_0_3": "Reception Rating 0-3",
    "dig_rating_0_3": "Dig Rating 0-3",
    "freeball_rating_0_3": "Freeball Rating 0-3",
    "blocks_per_set": "Blocks/Set",
    "APAA": "APAA",
    "PPAA": "PPAA",
    "ServePAA": "ServePAA",
    "BPAA": "BPAA",
    "SetPAA": "SetPAA",
    "Total_PAA": "PAA",
    "base_season": "Base Season",
    "target_season": "Target Season",
    "percentile_tier": "Percentile",
    "proj_sets_played": "Proj Sets",
    "proj_overall_ke": "Proj KE",
    "proj_overall_wke": "Proj wKE",
    "proj_wke_plus": "Proj wKE+",
    "proj_fbso_wke": "Proj FBSO wKE",
    "proj_trans_wke": "Proj Trans wKE",
    "proj_xBP": "Proj xBP",
    "proj_xbp_plus": "Proj xBP+",
    "proj_ace_rate": "Proj Ace Rate",
    "proj_reception_rating_0_3": "Proj Rec 0-3",
    "proj_dig_rating_0_3": "Proj Dig 0-3",
    "proj_freeball_rating_0_3": "Proj FB 0-3",
    "proj_blocks_per_set": "Proj Blocks/Set",
    "proj_APAA": "Proj APAA",
    "proj_PPAA": "Proj PPAA",
    "proj_ServePAA": "Proj ServePAA",
    "proj_BPAA": "Proj BPAA",
    "proj_SetPAA": "Proj SetPAA",
    "proj_total_paa": "Proj Total PAA",
}


def format_tier_dot(tier_val):
    s = str(tier_val).strip().lower()
    if s in ("pbp", "1", "1.0", "true"):
        return "🟢"
    return "🔵"


def is_pbp_tier(tier_val):
    return str(tier_val).strip().lower() in ("pbp", "1", "1.0", "true")


def render_source_legend():
    st.markdown(
        '<div class="source-legend">'
        '<strong>Data Source Key:</strong> &nbsp; '
        '🟢 = Verified Play-by-Play / <code>.dvw</code> Data (Full metrics active) &nbsp;&nbsp;|&nbsp;&nbsp; '
        '🔵 = Box-Score Data Only (PBP-only metrics such as <code>wKE+</code>, <code>xBP+</code>, and <code>PAA</code> are <code>N/A</code>)'
        '</div>',
        unsafe_allow_html=True
    )


def is_valid_sqlite(path):
    if not os.path.exists(path) or os.path.getsize(path) < 1_000_000:
        return False
    with open(path, "rb") as f:
        return f.read(16) == b"SQLite format 3\x00"


def ensure_database():
    if is_valid_sqlite(DB_PATH):
        return
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    if not REMOTE_DB_URL:
        return

    with st.spinner("Downloading volleyball database (first boot only, takes ~15–25 seconds)..."):
        tmp_path = DB_PATH + ".tmp"
        try:
            req = urllib.request.Request(
                REMOTE_DB_URL,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req) as resp, open(tmp_path, "wb") as out_file:
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    out_file.write(chunk)
        except Exception as e:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            st.error(f"Database download failed ({e}). URL tried: {REMOTE_DB_URL}")
            st.stop()

        if not is_valid_sqlite(tmp_path):
            os.remove(tmp_path)
            st.error("Downloaded file is not a valid SQLite database. Verify REMOTE_DB_URL.")
            st.stop()

        os.replace(tmp_path, DB_PATH)


def get_connection():
    ensure_database()
    if os.path.exists(DB_PATH):
        return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)
    return sqlite3.connect(DB_PATH, check_same_thread=False)


@st.cache_data(ttl=300)
def get_existing_tables():
    conn = get_connection()
    df = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table'", conn)
    conn.close()
    return set(df["name"].tolist())


@st.cache_data(ttl=300)
def get_table_columns(table_name):
    conn = get_connection()
    df = pd.read_sql(f"PRAGMA table_info({table_name})", conn)
    conn.close()
    return set(df["name"].tolist())


@st.cache_data(ttl=300)
def get_player_list():
    conn = get_connection()
    df = pd.read_sql(
        "SELECT DISTINCT player_name FROM season_stats WHERE player_name IS NOT NULL AND player_name != '' ORDER BY player_name ASC",
        conn
    )
    conn.close()
    return df["player_name"].tolist()


@st.cache_data(ttl=300)
def get_filter_options():
    conn = get_connection()
    cols = get_table_columns("season_stats")
    seasons = pd.read_sql(
        "SELECT DISTINCT CAST(season AS INTEGER) AS season FROM season_stats WHERE season IS NOT NULL ORDER BY season DESC",
        conn
    )["season"].dropna().astype(int).tolist()

    pos_order = ["OH", "MB", "OPP", "S", "L/DS"]
    raw_pos = pd.read_sql(
        "SELECT DISTINCT position FROM season_stats WHERE position IS NOT NULL AND position != 'Unknown'",
        conn
    )["position"].tolist()
    ordered_pos = [p for p in pos_order if p in raw_pos] + [p for p in sorted(raw_pos) if p not in pos_order]
    positions = ["All"] + ordered_pos

    leagues = ["All"]
    if "league" in cols:
        leagues += pd.read_sql(
            "SELECT DISTINCT TRIM(league) AS league FROM season_stats WHERE league IS NOT NULL AND TRIM(league) != '' ORDER BY league ASC",
            conn
        )["league"].tolist()
    confs = ["All"]
    if "conference" in cols:
        confs += pd.read_sql(
            "SELECT DISTINCT conference FROM season_stats WHERE conference IS NOT NULL AND conference != 'Unknown' ORDER BY conference ASC",
            conn
        )["conference"].tolist()

    team_col = "canonical_team" if "canonical_team" in cols else "primary_team"
    team_conf_df = pd.read_sql(
        f"SELECT DISTINCT {team_col} AS team, conference FROM season_stats WHERE {team_col} IS NOT NULL ORDER BY team ASC",
        conn
    )
    teams = sorted(team_conf_df["team"].dropna().unique().tolist())
    conn.close()
    return seasons, positions, leagues, confs, teams, team_conf_df


@st.cache_data(ttl=300)
def compute_player_comps(target_pid, target_pos, target_season):
    """Computes Top 5 most similar players within the same position using standardized z-scores."""
    conn = get_connection()
    cols = get_table_columns("season_stats")
    id_col = "canonical_player_id" if "canonical_player_id" in cols else "player_id"
    team_col = "canonical_team" if "canonical_team" in cols else "primary_team"

    metric_candidates = [
        "overall_wke", "fbso_wke", "trans_wke", "xBP",
        "reception_rating_0_3", "dig_rating_0_3", "blocks_per_set"
    ]
    avail_metrics = [m for m in metric_candidates if m in cols]
    if len(avail_metrics) < 3:
        conn.close()
        return pd.DataFrame()

    tier_filter = "AND data_source_tier = 'pbp'" if "data_source_tier" in cols else ""
    query = f"""
        SELECT {id_col} AS pid, player_name, {team_col} AS team, season, position, sets_played, overall_att,
               {', '.join(avail_metrics)}
        FROM season_stats
        WHERE position = ? AND sets_played >= 15 {tier_filter}
    """
    df = pd.read_sql(query, conn, params=(target_pos,))
    conn.close()

    if df.empty:
        return pd.DataFrame()

    for m in avail_metrics:
        df[m] = pd.to_numeric(df[m], errors="coerce")

    target_rows = df[(df["pid"] == target_pid) & (df["season"] == target_season)]
    if target_rows.empty:
        target_rows = df[df["pid"] == target_pid]
    if target_rows.empty:
        return pd.DataFrame()

    t_vec = target_rows.iloc[-1]
    peers = df[df["pid"] != target_pid].copy()
    if peers.empty:
        return pd.DataFrame()

    stds = peers[avail_metrics].std().replace(0, 1).fillna(1).astype(float)
    means = peers[avail_metrics].mean().fillna(0).astype(float)

    z_peers = ((peers[avail_metrics].fillna(means) - means) / stds).astype(float)
    z_target = ((t_vec[avail_metrics].fillna(means) - means) / stds).astype(float)

    sq_sum = ((z_peers - z_target) ** 2).sum(axis=1).astype(float)
    dist = np.sqrt(sq_sum)
    peers["Similarity"] = (100 / (1 + (dist / len(avail_metrics)))).round(1)

    top_comps = (
        peers.sort_values(by="Similarity", ascending=False)
        .drop_duplicates(subset=["pid"])
        .head(5)
    )
    out_cols = ["player_name", "team", "season", "Similarity"] + avail_metrics[:3]
    return top_comps[out_cols]


def build_column_config(df_cols):
    cfg = {}
    int_like = {
        "Rank", "base_season", "target_season", "sets_played",
        "overall_att", "overall_kills", "overall_errors",
        "serves_total", "aces", "serve_errors",
        "reception_attempts", "dig_attempts", "freeball_attempts", "total_blocks"
    }
    one_dec = {
        "wKE_plus", "xBP_plus", "proj_wke_plus", "proj_xbp_plus",
        "proj_sets_played", "reliability_score",
        "APAA", "SetPAA", "PPAA", "ServePAA", "BPAA", "Total_PAA",
        "proj_APAA", "proj_SetPAA", "proj_PPAA", "proj_ServePAA", "proj_BPAA",
        "proj_total_paa", "proj_Total_PAA"
    }
    for c in df_cols:
        lbl = DISPLAY_LABELS.get(c, c)
        hlp = STAT_HELP.get(c, "")
        if c in int_like:
            cfg[c] = st.column_config.NumberColumn(label=lbl, help=hlp, format="%d")
        elif c in STAT_HELP or c.startswith("proj_"):
            if c in one_dec:
                fmt = "%.1f"
            elif c.endswith("_rate") or c.endswith("_pct") or c.endswith("_share"):
                fmt = "%.2f%%"
            else:
                fmt = "%.4f"
            cfg[c] = st.column_config.NumberColumn(label=lbl, help=hlp, format=fmt)
        elif c in DISPLAY_LABELS:
            cfg[c] = st.column_config.Column(label=lbl)
    return cfg


def download_csv_button(df, filename, key):
    if df is not None and not df.empty:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Download Table as CSV",
            data=csv_bytes,
            file_name=filename,
            mime="text/csv",
            key=key
        )


def navigate_to_player(player_name):
    st.session_state["player_search_box"] = player_name
    st.session_state["active_nav"] = "🔍 Player Profile & Splits"
    st.query_params["player"] = player_name


def navigate_to_team(team_name, season_val=None, conf_name=None):
    if conf_name and conf_name != "Unknown":
        st.session_state["hub_conf"] = conf_name
    else:
        st.session_state["hub_conf"] = "All"
    st.session_state["hub_team"] = team_name
    if season_val is not None:
        st.session_state["hub_season"] = int(season_val)
    st.session_state["active_nav"] = "🏟️ Team & Conference Hubs"
    st.query_params["team"] = team_name


def get_any_col(row_obj, candidates):
    for cand in candidates:
        if cand in row_obj.index and pd.notna(row_obj[cand]):
            return row_obj[cand]
    return np.nan


# ---------------------------------------------------------
# HEADER, GLOSSARY & NAVIGATION
# ---------------------------------------------------------
st.title("🏐 NCAA & Pro Volleyball Analytics")

ensure_database()
if not os.path.exists(DB_PATH):
    st.error(f"Database not found at `{DB_PATH}`. Run `complie_unified_database2.py` first.")
    st.stop()

tables = get_existing_tables()
season_cols = get_table_columns("season_stats")
seasons_list, positions_list, leagues_list, confs_list, teams_list, team_conf_df = get_filter_options()
players = get_player_list()

qp_player = st.query_params.get("player", None)
if qp_player and qp_player in players and "player_search_box" not in st.session_state:
    st.session_state["player_search_box"] = qp_player

qp_team = st.query_params.get("team", None)
if qp_team and qp_team in teams_list and "hub_team" not in st.session_state:
    st.session_state["hub_team"] = qp_team
    if "active_nav" not in st.session_state:
        st.session_state["active_nav"] = "🏟️ Team & Conference Hubs"

with st.expander("📖 Stat Glossary & Formula Guide (Hover over any column header for quick tooltips)"):
    g_cols = st.columns(3)
    items = list(STAT_HELP.items())
    chunk = (len(items) + 2) // 3
    for idx, col in enumerate(g_cols):
        with col:
            for k, v in items[idx * chunk:(idx + 1) * chunk]:
                st.markdown(f"**`{DISPLAY_LABELS.get(k, k)}`**: {v}")

NAV_OPTIONS = [
    "🔍 Player Profile & Splits",
    "🏆 Positional & PAA Leaderboards",
    "🏟️ Team & Conference Hubs",
    "🔮 PAVE Projections"
]
if "active_nav" not in st.session_state or st.session_state["active_nav"] not in NAV_OPTIONS:
    st.session_state["active_nav"] = NAV_OPTIONS[0]

active_view = st.segmented_control(
    "Navigation",
    options=NAV_OPTIONS,
    key="active_nav",
    label_visibility="collapsed"
)
if not active_view:
    active_view = NAV_OPTIONS[0]

st.divider()

# =========================================================
# VIEW 1: PLAYER PROFILE, BASIC STATS & ADVANCED SPLITS
# =========================================================
if active_view == "🔍 Player Profile & Splits":
    render_source_legend()

    selected_player = st.selectbox(
        "Search Player Name",
        options=players,
        key="player_search_box"
    )

    if selected_player:
        st.query_params["player"] = selected_player
        conn = get_connection()
        p_seasons = pd.read_sql(
            "SELECT * FROM season_stats WHERE player_name = ? ORDER BY season ASC",
            conn,
            params=(selected_player,)
        )
        p_career = pd.read_sql(
            "SELECT * FROM career_stats WHERE player_name = ? LIMIT 1",
            conn,
            params=(selected_player,)
        ) if "career_stats" in tables else pd.DataFrame()

        if not p_seasons.empty:
            latest = p_seasons.iloc[-1]
            pid_col = "canonical_player_id" if "canonical_player_id" in p_seasons.columns else "player_id"
            active_pid = str(latest[pid_col])
            raw_pid = str(latest["player_id"]) if "player_id" in p_seasons.columns else active_pid
            team_col_p = "canonical_team" if "canonical_team" in p_seasons.columns else "primary_team"
            team_disp = latest.get(team_col_p) or "Unknown Team"
            conf_disp = latest.get("conference", "Unknown Conf")
            league_disp = latest.get("league", "NCAA")
            status_disp = latest.get("roster_status", "Active")
            tier_disp = latest.get("data_source_tier", "pbp") if "data_source_tier" in p_seasons.columns else "pbp"
            tier_dot = format_tier_dot(tier_disp)
            jersey_disp = latest.get("player_number", "")
            pos_disp = latest.get("position", "")
            class_disp = latest.get("year_in_school", "")
            path_disp = p_career.iloc[0]["career_school_path"] if (not p_career.empty and "career_school_path" in p_career.columns) else team_disp

            # Official Profile Biometrics & Serve Type (synced from player_biometrics)
            p_bio = pd.read_sql(
                "SELECT * FROM player_biometrics WHERE Player_ID = ? OR canonical_player_name = ? LIMIT 1",
                conn,
                params=(active_pid, selected_player)
            ) if "player_biometrics" in tables else pd.DataFrame()
            bio_row = p_bio.iloc[0] if not p_bio.empty else pd.Series(dtype="object")
            car_row = p_career.iloc[0] if not p_career.empty else pd.Series(dtype="object")

            def pick_bio(*cands):
                for c in cands:
                    for src_r in (latest, bio_row, car_row):
                        if c in src_r.index and pd.notna(src_r[c]):
                            val = src_r[c]
                            if str(val).strip() not in ("", "None", "nan", "N/A"):
                                return val
                return np.nan

            h_in = pd.to_numeric(pick_bio("height_inches"), errors="coerce")
            height_txt = f"{int(h_in)//12}'{int(h_in)%12}\" ({int(round(h_in*2.54))} cm)" if pd.notna(h_in) and h_in > 0 else "N/A"

            dob_raw = pick_bio("exact_birth_date", "dob")
            byr_raw = pd.to_numeric(pick_bio("birth_year"), errors="coerce")
            age_raw = pd.to_numeric(pick_bio("season_age", "latest_season_age"), errors="coerce")
            if pd.notna(dob_raw):
                dob_txt = f"{str(dob_raw)[:10]} (Age {int(age_raw)})" if pd.notna(age_raw) else str(dob_raw)[:10]
            elif pd.notna(byr_raw):
                dob_txt = f"~{int(byr_raw)} (Age ~{int(age_raw)})" if pd.notna(age_raw) else f"~{int(byr_raw)}"
            else:
                dob_txt = "N/A"

            spk_in = pd.to_numeric(pick_bio("spike_touch_in"), errors="coerce")
            spk_cm = pd.to_numeric(pick_bio("spike_touch_cm"), errors="coerce")
            if pd.notna(spk_in) and spk_in > 0:
                spk_txt = f"{int(spk_in)//12}'{int(spk_in)%12}\" ({int(round(spk_in*2.54))} cm)"
            elif pd.notna(spk_cm) and spk_cm > 0:
                spk_txt = f"{int(spk_cm)} cm"
            else:
                spk_txt = "N/A"

            blk_in = pd.to_numeric(pick_bio("block_touch_in"), errors="coerce")
            blk_cm = pd.to_numeric(pick_bio("block_touch_cm"), errors="coerce")
            if pd.notna(blk_in) and blk_in > 0:
                blk_txt = f"{int(blk_in)//12}'{int(blk_in)%12}\" ({int(round(blk_in*2.54))} cm)"
            elif pd.notna(blk_cm) and blk_cm > 0:
                blk_txt = f"{int(blk_cm)} cm"
            else:
                blk_txt = "N/A"

            hand_raw = pick_bio("dominant_hand", "handedness")
            hand_txt = str(hand_raw).strip() if pd.notna(hand_raw) else "N/A"
            nat_raw = pick_bio("nationality")
            nat_txt = f" &nbsp;|&nbsp; Nat: <strong>{str(nat_raw).strip()}</strong>" if pd.notna(nat_raw) else ""
            serve_type_txt = str(latest.get("primary_serve_type", "")).strip() or (str(car_row.get("primary_serve_type", "")).strip() if pd.notna(car_row.get("primary_serve_type")) else "") or ("N/A" if not is_pbp_tier(tier_disp) else "Unrecorded")

            st.markdown(f"""
            <div class="player-card">
                <div>
                    <span class="badge">{tier_dot}</span>
                    <span class="badge">{league_disp}</span>
                    <span class="badge">{conf_disp}</span>
                    <span class="badge badge-status">{status_disp}</span>
                </div>
                <h2>{selected_player} <span style="font-weight:400; color:#94A3B8;">| {'#' + str(jersey_disp) + ' ' if jersey_disp else ''}{pos_disp} ({class_disp})</span></h2>
                <div class="player-meta"><strong>Current Team:</strong> {team_disp} &nbsp;•&nbsp; <strong>Career Path:</strong> {path_disp}</div>
                <div class="bio-strip">
                    <strong>Official Bio & Traits:</strong> &nbsp;
                    Height: <strong>{height_txt}</strong> &nbsp;|&nbsp;
                    Handedness: <strong>{hand_txt}</strong> &nbsp;|&nbsp;
                    DOB / Age: <strong>{dob_txt}</strong>{nat_txt} &nbsp;|&nbsp;
                    Spike Touch: <strong>{spk_txt}</strong> &nbsp;|&nbsp;
                    Block Touch: <strong>{blk_txt}</strong> &nbsp;|&nbsp;
                    Serve Type: <strong>{serve_type_txt}</strong>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Clickable Team-Season Buttons
            stint_cols = [team_col_p, "season", "league"]
            if "conference" in p_seasons.columns:
                stint_cols.append("conference")
            played_stints_df = p_seasons[stint_cols].dropna(subset=[team_col_p]).drop_duplicates(subset=[team_col_p, "season"])
            if not played_stints_df.empty:
                st.caption("Click a Team / Season to view that roster:")
                btn_cols = st.columns(min(len(played_stints_df), 6))
                for idx_t, (_, trow) in enumerate(played_stints_df.iterrows()):
                    t_name = trow[team_col_p]
                    t_yr = int(trow["season"])
                    t_conf = trow.get("conference", "All")
                    if t_name in teams_list:
                        with btn_cols[idx_t % 6]:
                            st.button(
                                f"🏟️ {t_name} ({t_yr})",
                                key=f"jump_team_{active_pid}_{t_name}_{t_yr}_{idx_t}",
                                on_click=navigate_to_team,
                                args=(t_name, t_yr, t_conf),
                                width="stretch"
                            )

            # Top KPI Callout Row
            if not p_career.empty:
                car = p_career.iloc[0]
                k1, k2, k3, k4, k5, k6 = st.columns(6)
                k1.metric("Career KE", f"{car.get('career_overall_ke', 0.0):.4f}")
                k2.metric("Career wKE", f"{car.get('career_overall_wke', 0.0):.4f}" if pd.notna(car.get("career_overall_wke")) else "N/A")
                k3.metric("Career xBP", f"{car.get('career_xBP', 0.0):.4f}" if pd.notna(car.get("career_xBP")) else "N/A")
                k4.metric("Rec Rating (0-3)", f"{car.get('career_rec_rating_0_3', 0.0):.4f}" if pd.notna(car.get("career_rec_rating_0_3")) else "N/A")
                k5.metric("Blocks / Set", f"{car.get('career_blocks_per_set', 0.0):.4f}")
                paa_val = car.get("career_Total_PAA")
                k6.metric("Career PAA", f"{paa_val:.1f}" if pd.notna(paa_val) else "N/A")

            # ---------------------------------------------------------
            # BASIC STATS TABLE (Exact 22-column order requested)
            # season, source, team, league, year, sets played, KE, wKE+,
            # serves, aces, service errors, xBP+, reception rating 0-3,
            # dig rating 0-3, freeball rating 0-3, blocks per set,
            # APAA, PPAA, ServePAA, BPAA, SetPAA, PAA
            # ---------------------------------------------------------
            st.markdown("#### Season Progression & PAVE Forecasts")
            p_seasons_disp = p_seasons.copy()
            p_seasons_disp["Source"] = p_seasons_disp["data_source_tier"].apply(format_tier_dot) if "data_source_tier" in p_seasons_disp.columns else "🟢"
            p_seasons_disp["team"] = p_seasons_disp[team_col_p] if team_col_p in p_seasons_disp.columns else ""
            p_seasons_disp["year"] = p_seasons_disp["year_in_school"] if "year_in_school" in p_seasons_disp.columns else ""

            basic_cols_order = [
                "season", "Source", "team", "league", "year", "sets_played",
                "overall_ke", "wKE_plus",
                "serves_total", "aces", "serve_errors", "xBP_plus",
                "reception_rating_0_3", "dig_rating_0_3", "freeball_rating_0_3",
                "blocks_per_set", "APAA", "PPAA", "ServePAA", "BPAA", "SetPAA", "Total_PAA"
            ]
            for req_c in basic_cols_order:
                if req_c not in p_seasons_disp.columns:
                    p_seasons_disp[req_c] = np.nan

            grid_df = p_seasons_disp[basic_cols_order].copy()
            grid_df["season"] = grid_df["season"].astype(str)

            next_yr = int(p_seasons["season"].max()) + 1
            proj_df = pd.DataFrame()
            if "projections" in tables:
                proj_df = pd.read_sql(
                    "SELECT * FROM projections WHERE (player_id = ? OR player_id = ? OR player_name = ?) AND CAST(target_season AS INTEGER) = ?",
                    conn,
                    params=(active_pid, raw_pid, selected_player, next_yr)
                )

            proj_rows = []
            if not proj_df.empty and "percentile_tier" in proj_df.columns:
                tier_specs = [
                    ("10th", f"{next_yr} PAVE (10th - Floor)"),
                    ("50th", f"{next_yr} PAVE (50th - Median)"),
                    ("90th", f"{next_yr} PAVE (90th - Ceiling)"),
                ]
                for t_key, tier_label in tier_specs:
                    match_t = proj_df[proj_df["percentile_tier"].astype(str).str.contains(t_key, na=False)]
                    if not match_t.empty:
                        mr = match_t.iloc[0]
                        prow = {c: np.nan for c in basic_cols_order}
                        prow["season"] = tier_label
                        prow["Source"] = format_tier_dot(mr.get("data_tier", mr.get("data_source_tier", tier_disp)))
                        prow["team"] = mr.get("target_team", mr.get("team", team_disp))
                        prow["league"] = mr.get("target_league", mr.get("league", league_disp))
                        prow["year"] = "Proj"
                        prow["sets_played"] = get_any_col(mr, ["proj_sets_played"])
                        prow["overall_ke"] = get_any_col(mr, ["proj_overall_ke", "proj_ke"])
                        prow["wKE_plus"] = get_any_col(mr, ["proj_wke_plus"])
                        prow["xBP_plus"] = get_any_col(mr, ["proj_xbp_plus"])
                        prow["reception_rating_0_3"] = get_any_col(mr, ["proj_reception_rating_0_3", "proj_rec_rating"])
                        prow["dig_rating_0_3"] = get_any_col(mr, ["proj_dig_rating_0_3", "proj_dig_rating"])
                        prow["freeball_rating_0_3"] = get_any_col(mr, ["proj_freeball_rating_0_3"])
                        prow["blocks_per_set"] = get_any_col(mr, ["proj_blocks_per_set"])
                        prow["APAA"] = get_any_col(mr, ["proj_APAA"])
                        prow["PPAA"] = get_any_col(mr, ["proj_PPAA"])
                        prow["ServePAA"] = get_any_col(mr, ["proj_ServePAA"])
                        prow["BPAA"] = get_any_col(mr, ["proj_BPAA"])
                        prow["SetPAA"] = get_any_col(mr, ["proj_SetPAA"])
                        prow["Total_PAA"] = get_any_col(mr, ["proj_total_paa", "proj_Total_PAA"])
                        proj_rows.append(prow)

            combined_grid = pd.concat([grid_df, pd.DataFrame(proj_rows)], ignore_index=True) if proj_rows else grid_df
            st.dataframe(
                combined_grid,
                width="stretch",
                hide_index=True,
                column_config=build_column_config(combined_grid.columns)
            )
            download_csv_button(combined_grid, f"{selected_player.replace(' ', '_')}_basic_stats.csv", "dl_season_grid")

            # ---------------------------------------------------------
            # ADVANCED & FILTERABLE STATS SECTION
            # ---------------------------------------------------------
            st.markdown("#### Advanced & Filterable Stats")

            adv_cols = [
                "season", "Source", "team", "league",
                "overall_att", "overall_kills", "overall_errors", "overall_wke",
                "ke_on_perf_pass", "ke_on_pos_pass", "ke_on_med_pass", "ke_on_poor_pass",
                "fbso_wke", "trans_wke",
                "xBP", "ace_rate", "serve_error_rate",
                "primary_serve_type", "jump_serve_pct", "jump_float_pct", "standing_serve_pct",
                "reception_attempts", "rec_perf_rate", "rec_pos_rate", "rec_med_rate", "rec_poor_rate",
                "dig_attempts", "freeball_attempts", "total_blocks"
            ]
            avail_adv = [c for c in adv_cols if c in p_seasons_disp.columns]
            if len(avail_adv) > 4:
                with st.expander("📈 Advanced Season Metrics (Raw wKE/xBP, Pass-Type Swing Splits & Distributions)", expanded=False):
                    adv_df = p_seasons_disp[avail_adv].copy()
                    adv_df["season"] = adv_df["season"].astype(str)
                    for rate_c in [c for c in avail_adv if c.endswith("_rate") or c.endswith("_pct")]:
                        adv_df[rate_c] = (pd.to_numeric(adv_df[rate_c], errors="coerce") * 100).round(2)
                    st.dataframe(adv_df, width="stretch", hide_index=True, column_config=build_column_config(adv_df.columns))

            # Interactive Situational & Positional Splits (PBP-verified seasons)
            if "granular_splits" in tables and is_pbp_tier(tier_disp):
                with st.popover("🎛️ Filter Situational Splits (Swing Zone, Pass Quality, Home/Away, Conference)"):
                    f_col1, f_col2 = st.columns(2)
                    with f_col1:
                        sel_seasons_sp = st.multiselect(
                            "Seasons",
                            options=sorted(p_seasons["season"].unique().tolist()),
                            default=sorted(p_seasons["season"].unique().tolist()),
                            key="sp_seasons"
                        )
                        st.markdown("**Location**")
                        chk_home = st.checkbox("Home Matches", value=True, key="chk_home")
                        chk_away = st.checkbox("Away Matches", value=True, key="chk_away")
                        st.markdown("**Match Type**")
                        chk_inconf = st.checkbox("In-Conference", value=True, key="chk_inconf")
                        chk_outconf = st.checkbox("Out-of-Conference", value=True, key="chk_outconf")
                    with f_col2:
                        st.markdown("**Swing Position / Zone**")
                        chk_left = st.checkbox("Left Pin (OH)", value=True, key="chk_left")
                        chk_mid = st.checkbox("Middle (MB)", value=True, key="chk_mid")
                        chk_right = st.checkbox("Right Pin (OPP)", value=True, key="chk_right")
                        chk_back = st.checkbox("Back-Row / Pipe", value=True, key="chk_back")
                        chk_other_z = st.checkbox("Other / Non-Attack Touches", value=True, key="chk_other_z")
                        st.markdown("**Incoming Pass / Set Quality**")
                        chk_p_perf = st.checkbox("Perfect (#)", value=True, key="chk_p_perf")
                        chk_p_pos = st.checkbox("Positive (+)", value=True, key="chk_p_pos")
                        chk_p_med = st.checkbox("Medium (!)", value=True, key="chk_p_med")
                        chk_p_poor = st.checkbox("Poor (- /)", value=True, key="chk_p_poor")
                        chk_p_unk = st.checkbox("Unrated / Serve / Block", value=True, key="chk_p_unk")

                ha_list = [x for x, flag in [("Home", chk_home), ("Away", chk_away)] if flag]
                conf_list = [x for x, flag in [("In-Conference", chk_inconf), ("Out-of-Conference", chk_outconf)] if flag]
                zone_list = [x for x, flag in [("Left", chk_left), ("Middle", chk_mid), ("Right", chk_right), ("BackRow", chk_back), ("Other", chk_other_z), ("N/A", chk_other_z)] if flag]
                pass_list = [x for x, flag in [("perf", chk_p_perf), ("pos", chk_p_pos), ("med", chk_p_med), ("poor", chk_p_poor), ("unknown", chk_p_unk), ("N/A", chk_p_unk)] if flag]

                if sel_seasons_sp and ha_list and conf_list and zone_list and pass_list:
                    sp_query = f"""
                        SELECT season,
                               SUM(att) AS att, SUM(kills) AS kills, SUM(errors) AS errors,
                               SUM(serves) AS serves, SUM(aces) AS aces, SUM(serve_errors) AS serve_errors,
                               SUM(xbp_pts) AS xbp_pts,
                               SUM(rec_att) AS rec_att, SUM(rec_pts) AS rec_pts,
                               SUM(dig_att) AS dig_att, SUM(dig_pts) AS dig_pts,
                               SUM(fb_att) AS fb_att, SUM(fb_pts) AS fb_pts,
                               SUM(blocks) AS blocks
                        FROM granular_splits
                        WHERE canonical_player_id = ?
                          AND season IN ({','.join(['?'] * len(sel_seasons_sp))})
                          AND home_away IN ({','.join(['?'] * len(ha_list))})
                          AND is_conference IN ({','.join(['?'] * len(conf_list))})
                          AND swing_zone IN ({','.join(['?'] * len(zone_list))})
                          AND pass_quality IN ({','.join(['?'] * len(pass_list))})
                        GROUP BY season
                        ORDER BY season ASC
                    """
                    sp_params = [active_pid] + sel_seasons_sp + ha_list + conf_list + zone_list + pass_list
                    sp_res = pd.read_sql(sp_query, conn, params=sp_params)
                    if not sp_res.empty:
                        sp_res["overall_ke"] = np.where(sp_res["att"] > 0, ((sp_res["kills"] - sp_res["errors"]) / sp_res["att"]).round(4), 0.0)
                        sp_res["xBP"] = np.where(sp_res["serves"] > 0, (sp_res["xbp_pts"] / sp_res["serves"]).round(4), 0.0)
                        sp_res["reception_rating_0_3"] = np.where(sp_res["rec_att"] > 0, (sp_res["rec_pts"] / sp_res["rec_att"]).round(4), 0.0)
                        sp_res["dig_rating_0_3"] = np.where(sp_res["dig_att"] > 0, (sp_res["dig_pts"] / sp_res["dig_att"]).round(4), 0.0)
                        sp_res = sp_res.drop(columns=["xbp_pts", "rec_pts", "dig_pts", "fb_pts"])
                        st.dataframe(sp_res, width="stretch", hide_index=True, column_config=build_column_config(sp_res.columns))

            # Game Logs + Clickable Player Comps
            sub_col1, sub_col2 = st.columns([2.1, 1.1])
            with sub_col1:
                st.markdown("#### Match-by-Match Game Log")
                if "match_stats" in tables:
                    log_season = st.selectbox(
                        "Game Log Season",
                        options=sorted(p_seasons["season"].unique().tolist(), reverse=True),
                        key="gamelog_season_sel"
                    )
                    logs_df = pd.read_sql(
                        """
                        SELECT match_date, canonical_opponent AS opponent, home_away, is_conference,
                               result, sets_played, kills, errors, att, ke AS overall_ke, wke AS overall_wke,
                               serves, aces, serve_errors, xBP, rec_att, rec_rating AS reception_rating_0_3,
                               digs, dig_rating AS dig_rating_0_3, blocks
                        FROM match_stats
                        WHERE canonical_player_id = ? AND season = ?
                        ORDER BY match_date ASC
                        """,
                        conn,
                        params=(active_pid, log_season)
                    )
                    if not logs_df.empty:
                        st.dataframe(logs_df, width="stretch", hide_index=True, column_config=build_column_config(logs_df.columns))
                        download_csv_button(logs_df, f"{selected_player.replace(' ', '_')}_{log_season}_gamelog.csv", "dl_gamelog")
                    else:
                        st.info("No match logs found for this season.")

            with sub_col2:
                st.markdown("#### Top 5 Similar Players (Click to View)")
                if is_pbp_tier(tier_disp):
                    comps_df = compute_player_comps(active_pid, pos_disp, int(latest["season"]))
                    if not comps_df.empty:
                        for c_idx, crow in comps_df.iterrows():
                            comp_name = crow["player_name"]
                            comp_team = crow["team"]
                            comp_yr = int(crow["season"])
                            comp_sim = crow["Similarity"]
                            comp_wke = crow.get("overall_wke", 0.0)
                            st.button(
                                f"👤 {comp_name} ({comp_team} '{str(comp_yr)[-2:]}) — {comp_sim}% match | wKE {comp_wke:.3f}",
                                key=f"comp_btn_{active_pid}_{c_idx}_{comp_name}",
                                on_click=navigate_to_player,
                                args=(comp_name,),
                                width="stretch"
                            )
                    else:
                        st.info("Not enough positional volume to compute comps.")
                else:
                    st.info("🔵 PBP similarity comps require `.dvw` / PBP data.")

        conn.close()

# =========================================================
# VIEW 2: POSITIONAL & PAA LEADERBOARDS (ADAPTABLE RANKING)
# =========================================================
elif active_view == "🏆 Positional & PAA Leaderboards":
    st.subheader("Positional & PAA Leaderboards")
    render_source_legend()

    lb_c1, lb_c2, lb_c3, lb_c4, lb_c5, lb_c6 = st.columns([1.1, 1.0, 1.0, 1.3, 1.2, 1.0])
    with lb_c1:
        lb_league = st.selectbox("1. League", options=leagues_list, key="lb_league")

    conn_opt = get_connection()
    if lb_league != "All" and "league" in season_cols:
        avail_seasons = pd.read_sql(
            "SELECT DISTINCT CAST(season AS INTEGER) AS season FROM season_stats WHERE TRIM(league) = ? ORDER BY season DESC",
            conn_opt,
            params=(lb_league,)
        )["season"].dropna().astype(int).tolist()
    else:
        avail_seasons = [int(s) for s in seasons_list]
    conn_opt.close()

    if not avail_seasons:
        avail_seasons = [int(s) for s in seasons_list]
    if "lb_season" in st.session_state and st.session_state["lb_season"] not in avail_seasons:
        st.session_state["lb_season"] = avail_seasons[0]

    with lb_c2:
        lb_season = st.selectbox("2. Season", options=avail_seasons, key="lb_season")
    with lb_c3:
        lb_pos = st.selectbox("3. Position", options=positions_list, key="lb_pos")
    with lb_c4:
        lb_mode = st.radio("Stat View", options=["Rate Stats", "Counting & PAA Totals"], horizontal=True, key="lb_mode")
    with lb_c5:
        if lb_mode == "Rate Stats":
            rank_options = {
                "wKE+": "wKE_plus",
                "xBP+": "xBP_plus",
                "KE": "overall_ke",
                "Raw wKE": "overall_wke",
                "Raw xBP": "xBP",
                "Reception Rating 0-3": "reception_rating_0_3",
                "Dig Rating 0-3": "dig_rating_0_3",
                "Freeball Rating 0-3": "freeball_rating_0_3",
                "Blocks/Set": "blocks_per_set",
                "Ace Rate": "ace_rate",
                "Sets Played": "sets_played",
            }
        else:
            rank_options = {
                "Total PAA": "Total_PAA",
                "APAA": "APAA",
                "PPAA": "PPAA",
                "ServePAA": "ServePAA",
                "BPAA": "BPAA",
                "SetPAA": "SetPAA",
                "Kills": "overall_kills",
                "Aces": "aces",
                "Total Blocks": "total_blocks",
                "Sets Played": "sets_played",
            }
        avail_rank_labels = [lbl for lbl, col in rank_options.items() if col in season_cols]
        lb_rank_by_label = st.selectbox("4. Rank By", options=avail_rank_labels, key=f"lb_rank_by_{lb_mode}")
        lb_rank_col = rank_options[lb_rank_by_label]

    with lb_c6:
        min_att = st.number_input("Min Touches", value=75, step=25, key="lb_min_att")

    team_col = "canonical_team" if "canonical_team" in season_cols else "primary_team"
    if lb_mode == "Rate Stats":
        desired_cols = [
            "player_name", "data_source_tier", "league", f"{team_col} AS team", "position", "year_in_school", "sets_played",
            "overall_att", "overall_ke", "wKE_plus", "overall_wke",
            "ke_on_perf_pass", "ke_on_poor_pass", "fbso_wke", "trans_wke",
            "serves_total", "primary_serve_type", "xBP_plus", "xBP", "ace_rate",
            "reception_rating_0_3", "dig_rating_0_3", "freeball_rating_0_3", "blocks_per_set"
        ]
    else:
        desired_cols = [
            "player_name", "data_source_tier", "league", f"{team_col} AS team", "position", "year_in_school", "sets_played",
            "overall_att", "overall_kills", "overall_errors", "serves_total", "aces", "serve_errors",
            "reception_attempts", "dig_attempts", "freeball_attempts", "total_blocks",
            "APAA", "PPAA", "ServePAA", "BPAA", "SetPAA", "Total_PAA"
        ]

    valid_select = [c for c in desired_cols if c.split(" AS ")[0] in season_cols]

    vol_checks = [
        f"{col} >= ?"
        for col in ["overall_att", "serves_total", "reception_attempts", "dig_attempts", "set_attempts"]
        if col in season_cols
    ]
    vol_sql = f"AND ({' OR '.join(vol_checks)})" if vol_checks else ""
    params = [int(lb_season)] + ([min_att] * len(vol_checks))

    query = f"""
        SELECT {', '.join(valid_select)}
        FROM season_stats
        WHERE CAST(season AS INTEGER) = ?
          {vol_sql}
    """

    if lb_league != "All" and "league" in season_cols:
        query += " AND TRIM(league) = ?"
        params.append(lb_league)
    if lb_pos != "All" and "position" in season_cols:
        query += " AND position = ?"
        params.append(lb_pos)

    conn = get_connection()
    lb_df = pd.read_sql(query, conn, params=params)
    conn.close()

    if not lb_df.empty:
        # Adaptable Ranking: dynamically sort by chosen metric and assign Rank 1..N
        if lb_rank_col in lb_df.columns:
            lb_df[lb_rank_col] = pd.to_numeric(lb_df[lb_rank_col], errors="coerce")
            lb_df = lb_df.sort_values(by=lb_rank_col, ascending=False, na_position="last").reset_index(drop=True)

        lb_df.insert(0, "Rank", range(1, len(lb_df) + 1))
        if "data_source_tier" in lb_df.columns:
            lb_df["data_source_tier"] = lb_df["data_source_tier"].apply(format_tier_dot)
            lb_df = lb_df.rename(columns={"data_source_tier": "Source"})
        else:
            lb_df.insert(2, "Source", "🟢")

    st.caption(f"Showing **{len(lb_df):,}** qualified players for **{lb_league} ({lb_season})** — Ranked by **{lb_rank_by_label}**.")
    st.dataframe(lb_df, width="stretch", hide_index=True, column_config=build_column_config(lb_df.columns))
    download_csv_button(lb_df, f"leaderboard_{lb_league}_{lb_season}_{lb_pos}.csv", "dl_leaderboard")

# =========================================================
# VIEW 3: TEAM & CONFERENCE HUBS
# =========================================================
elif active_view == "🏟️ Team & Conference Hubs":
    st.subheader("Team & Conference Hubs")
    render_source_legend()

    hub_c1, hub_c2, hub_c3 = st.columns(3)
    with hub_c1:
        hub_season = st.selectbox("Season", options=seasons_list, key="hub_season")
    with hub_c2:
        hub_conf = st.selectbox("1. Filter by Conference", options=confs_list, key="hub_conf")

    if hub_conf != "All" and not team_conf_df.empty:
        filtered_teams = sorted(team_conf_df[team_conf_df["conference"] == hub_conf]["team"].dropna().unique().tolist())
        if not filtered_teams:
            filtered_teams = teams_list
    else:
        filtered_teams = teams_list

    if "hub_team" in st.session_state and st.session_state["hub_team"] not in filtered_teams and filtered_teams:
        st.session_state["hub_team"] = filtered_teams[0]

    with hub_c3:
        hub_team = st.selectbox("2. Select Team", options=filtered_teams, key="hub_team")

    conn = get_connection()
    team_col = "canonical_team" if "canonical_team" in season_cols else "primary_team"

    if hub_team:
        st.query_params["team"] = hub_team
        t_cols = [
            "player_name", "data_source_tier", "league", "player_number", "position", "year_in_school", "sets_played",
            "overall_att", "overall_kills", "overall_ke", "wKE_plus",
            "serves_total", "aces", "serve_errors", "xBP_plus",
            "reception_rating_0_3", "dig_rating_0_3", "freeball_rating_0_3", "blocks_per_set",
            "APAA", "PPAA", "ServePAA", "BPAA", "SetPAA", "Total_PAA"
        ]
        valid_t_cols = [c for c in t_cols if c in season_cols]
        roster_df = pd.read_sql(
            f"SELECT {', '.join(valid_t_cols)} FROM season_stats WHERE CAST(season AS INTEGER) = ? AND {team_col} = ? ORDER BY sets_played DESC, overall_att DESC",
            conn,
            params=(int(hub_season), hub_team)
        )
        st.markdown(f"#### {hub_team} Roster & Individual Performance ({hub_season})")
        if not roster_df.empty:
            if "data_source_tier" in roster_df.columns:
                roster_df["data_source_tier"] = roster_df["data_source_tier"].apply(format_tier_dot)
                roster_df = roster_df.rename(columns={"data_source_tier": "Source"})
            st.dataframe(roster_df, width="stretch", hide_index=True, column_config=build_column_config(roster_df.columns))
            download_csv_button(roster_df, f"{hub_team.replace(' ', '_')}_{hub_season}_roster.csv", "dl_team_roster")

            st.markdown("##### Open Player Profile:")
            p_btn_cols = st.columns(4)
            for p_idx, (_, rrow) in enumerate(roster_df.iterrows()):
                pname = rrow["player_name"]
                ppos = rrow.get("position", "")
                pnum = rrow.get("player_number", "")
                label = f"👤 {pname} ({'#' + str(pnum) + ' ' if pnum else ''}{ppos})"
                with p_btn_cols[p_idx % 4]:
                    st.button(
                        label,
                        key=f"hub_player_btn_{hub_team}_{hub_season}_{p_idx}_{pname}",
                        on_click=navigate_to_player,
                        args=(pname,),
                        width="stretch"
                    )
        else:
            st.info(f"No roster records found for {hub_team} in {hub_season}.")

    if hub_conf != "All" and "conference" in season_cols:
        st.markdown(f"#### {hub_conf} Team Standings & Efficiency Summary ({hub_season})")
        conf_df = pd.read_sql(
            f"""
            SELECT {team_col} AS team,
                   league,
                   COUNT(DISTINCT player_name) AS roster_size,
                   SUM(overall_att) AS total_att,
                   SUM(overall_kills) AS total_kills,
                   ROUND(AVG(overall_ke), 4) AS avg_player_ke,
                   ROUND(AVG(wKE_plus), 1) AS avg_player_wke_plus,
                   ROUND(SUM(Total_PAA), 1) AS team_Total_PAA
            FROM season_stats
            WHERE CAST(season AS INTEGER) = ? AND conference = ?
            GROUP BY {team_col}, league
            ORDER BY team_Total_PAA DESC NULLS LAST, avg_player_ke DESC
            """,
            conn,
            params=(int(hub_season), hub_conf)
        )
        st.dataframe(conf_df, width="stretch", hide_index=True, column_config=build_column_config(conf_df.columns))

    conn.close()

# =========================================================
# VIEW 4: PAVE PROJECTIONS (ADAPTABLE RANKING, NO 3 HISTORICAL SEASONS)
# =========================================================
elif active_view == "🔮 PAVE Projections":
    st.subheader("🔮 PAVE Projections")
    render_source_legend()

    if "projections" not in tables:
        st.info("No `projections` table found yet.")
    else:
        conn = get_connection()
        p_cols = get_table_columns("projections")
        lg_col = "target_league" if "target_league" in p_cols else "league"
        tm_col = "target_team" if "target_team" in p_cols else "team"
        tier_col = "data_tier" if "data_tier" in p_cols else "data_source_tier"

        proj_seasons = pd.read_sql(
            "SELECT DISTINCT CAST(target_season AS INTEGER) AS ts FROM projections WHERE target_season IS NOT NULL ORDER BY ts DESC",
            conn
        )["ts"].dropna().astype(int).tolist()

        proj_leagues = ["All"]
        if lg_col in p_cols:
            proj_leagues += pd.read_sql(
                f"SELECT DISTINCT TRIM({lg_col}) AS lg FROM projections WHERE {lg_col} IS NOT NULL AND TRIM({lg_col}) != '' ORDER BY lg ASC",
                conn
            )["lg"].tolist()

        proj_teams = ["All"]
        if tm_col in p_cols:
            proj_teams += pd.read_sql(
                f"SELECT DISTINCT {tm_col} AS tm FROM projections WHERE {tm_col} IS NOT NULL AND TRIM({tm_col}) != '' ORDER BY tm ASC",
                conn
            )["tm"].tolist()

        p_c1, p_c2, p_c3, p_c4, p_c5, p_c6, p_c7 = st.columns([1.0, 1.1, 1.0, 0.9, 1.2, 1.0, 1.1])
        with p_c1:
            pr_season = st.selectbox("1. Target Season", options=["All"] + proj_seasons, index=1 if proj_seasons else 0, key="pr_season")
        with p_c2:
            pr_pct = st.selectbox("2. Percentile", options=["50th (Median)", "10th (Floor)", "90th (Ceiling)", "All"], key="pr_pct")
        with p_c3:
            pr_league = st.selectbox("3. League", options=proj_leagues, key="pr_league")
        with p_c4:
            pr_pos = st.selectbox("4. Position", options=positions_list, key="pr_pos")
        with p_c5:
            pr_team = st.selectbox("5. Team", options=proj_teams, key="pr_team")
        with p_c6:
            pr_tier_filter = st.selectbox("6. Source", options=["All", "🟢", "🔵"], key="pr_tier_filter")
        with p_c7:
            pave_rank_options = {
                "Total PAA": "proj_total_paa" if "proj_total_paa" in p_cols else "proj_Total_PAA",
                "xBP+": "proj_xbp_plus",
                "wKE+": "proj_wke_plus",
                "KE": "proj_overall_ke",
                "Raw wKE": "proj_overall_wke",
                "Raw xBP": "proj_xBP",
                "Reception Rating 0-3": "proj_reception_rating_0_3",
                "Dig Rating 0-3": "proj_dig_rating_0_3",
                "Freeball Rating 0-3": "proj_freeball_rating_0_3",
                "Blocks/Set": "proj_blocks_per_set",
                "APAA": "proj_APAA",
                "PPAA": "proj_PPAA",
                "ServePAA": "proj_ServePAA",
                "BPAA": "proj_BPAA",
                "SetPAA": "proj_SetPAA",
                "Sets Played": "proj_sets_played",
            }
            avail_pave_ranks = [lbl for lbl, col in pave_rank_options.items() if col in p_cols]
            pr_rank_label = st.selectbox("7. Rank By", options=avail_pave_ranks, key="pr_rank_by")
            pr_rank_col = pave_rank_options[pr_rank_label]

        # Note: top_3_comps (3 similar historical seasons) is intentionally excluded
        desired_p_cols = [
            "player_name",
            f"{tier_col} AS Source" if tier_col in p_cols else None,
            f"{lg_col} AS league" if lg_col in p_cols else None,
            f"{tm_col} AS team" if tm_col in p_cols else None,
            "position" if "position" in p_cols else None,
            "base_season" if "base_season" in p_cols else ("source_season" if "source_season" in p_cols else None),
            "target_season" if "target_season" in p_cols else None,
            "percentile_tier" if "percentile_tier" in p_cols else None,
            "proj_sets_played" if "proj_sets_played" in p_cols else None,
            "proj_overall_ke" if "proj_overall_ke" in p_cols else ("proj_ke" if "proj_ke" in p_cols else None),
            "proj_wke_plus" if "proj_wke_plus" in p_cols else None,
            "proj_overall_wke" if "proj_overall_wke" in p_cols else ("proj_wke" if "proj_wke" in p_cols else None),
            "proj_fbso_wke" if "proj_fbso_wke" in p_cols else None,
            "proj_trans_wke" if "proj_trans_wke" in p_cols else None,
            "proj_xbp_plus" if "proj_xbp_plus" in p_cols else None,
            "proj_xBP" if "proj_xBP" in p_cols else ("proj_xbp" if "proj_xbp" in p_cols else None),
            "proj_ace_rate" if "proj_ace_rate" in p_cols else None,
            "proj_reception_rating_0_3" if "proj_reception_rating_0_3" in p_cols else ("proj_rec_rating" if "proj_rec_rating" in p_cols else None),
            "proj_dig_rating_0_3" if "proj_dig_rating_0_3" in p_cols else ("proj_dig_rating" if "proj_dig_rating" in p_cols else None),
            "proj_freeball_rating_0_3" if "proj_freeball_rating_0_3" in p_cols else None,
            "proj_blocks_per_set" if "proj_blocks_per_set" in p_cols else None,
            "proj_APAA" if "proj_APAA" in p_cols else None,
            "proj_PPAA" if "proj_PPAA" in p_cols else None,
            "proj_ServePAA" if "proj_ServePAA" in p_cols else None,
            "proj_BPAA" if "proj_BPAA" in p_cols else None,
            "proj_SetPAA" if "proj_SetPAA" in p_cols else None,
            "proj_total_paa" if "proj_total_paa" in p_cols else ("proj_Total_PAA" if "proj_Total_PAA" in p_cols else None),
        ]
        select_p = [c for c in desired_p_cols if c is not None]

        q_proj = f"SELECT {', '.join(select_p)} FROM projections WHERE 1=1"
        p_params = []

        if pr_season != "All":
            q_proj += " AND CAST(target_season AS INTEGER) = ?"
            p_params.append(int(pr_season))
        if pr_pct != "All" and "percentile_tier" in p_cols:
            pct_prefix = pr_pct.split(" ")[0]
            q_proj += " AND percentile_tier LIKE ?"
            p_params.append(f"{pct_prefix}%")
        if pr_league != "All" and lg_col in p_cols:
            q_proj += f" AND TRIM({lg_col}) = ?"
            p_params.append(pr_league)
        if pr_pos != "All" and "position" in p_cols:
            q_proj += " AND position = ?"
            p_params.append(pr_pos)
        if pr_team != "All" and tm_col in p_cols:
            q_proj += f" AND {tm_col} = ?"
            p_params.append(pr_team)
        if tier_col in p_cols:
            if pr_tier_filter == "🟢":
                q_proj += f" AND {tier_col} IN (1, 'pbp')"
            elif pr_tier_filter == "🔵":
                q_proj += f" AND {tier_col} NOT IN (1, 'pbp')"

        # Sort in SQL by the chosen metric first so TOP 500 reflects the selected ranking stat
        if pr_rank_col in p_cols:
            q_proj += f" ORDER BY {pr_rank_col} DESC NULLS LAST LIMIT 500"
        else:
            q_proj += " ORDER BY player_name ASC LIMIT 500"

        proj_res = pd.read_sql(q_proj, conn, params=p_params)
        conn.close()

        if not proj_res.empty:
            if pr_rank_col in proj_res.columns:
                proj_res[pr_rank_col] = pd.to_numeric(proj_res[pr_rank_col], errors="coerce")
                proj_res = proj_res.sort_values(by=pr_rank_col, ascending=False, na_position="last").reset_index(drop=True)

            proj_res.insert(0, "Rank", range(1, len(proj_res) + 1))
            if "Source" in proj_res.columns:
                proj_res["Source"] = proj_res["Source"].apply(format_tier_dot)
            else:
                proj_res.insert(2, "Source", "🟢")

            st.caption(f"Showing **{len(proj_res):,}** PAVE projections for **{pr_season}** ({pr_pct}) — Ranked by **{pr_rank_label}**.")
            st.dataframe(proj_res, width="stretch", hide_index=True, column_config=build_column_config(proj_res.columns))
            download_csv_button(proj_res, f"pave_projections_{pr_season}.csv", "dl_projections")
        else:
            st.info("No PAVE projections match the selected filters.")
