"""Shared UI styles for the Streamlit dashboard."""

STYLE = """
<style>
    .stApp { background: #F3F6FA; }
    [data-testid="stMainBlockContainer"] { max-width: 1500px; padding-top: 3.1rem; padding-bottom: 3rem; }
    [data-testid="stSidebar"] { background: linear-gradient(160deg,#112B3E,#0C2332); }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3, [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #E7F3F4; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label p { color: #E7F3F4; }
    [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] { background: #F0F7F8; }
    [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] p { color: #163346; }
    .odk-brand { display: flex; align-items: center; gap: .7rem; margin: .5rem 0 1.5rem; }
    .odk-mark { background: #32D1BC; color: #102F3D; width: 36px; height: 36px;
      display: grid; place-items: center; border-radius: 10px; font-weight: 800; font-size: 18px; }
    .odk-brand-name { color: #fff; font-size: 19px; font-weight: 750; letter-spacing: -.5px; }
    .odk-header { padding: 1.4rem 1.75rem; border: 1px solid #183E50;
      border-radius: 18px; background: linear-gradient(115deg,#12364B 15%,#075D62 100%);
      margin-bottom: 0.4rem; box-shadow: 0 4px 15px rgba(18,51,68,.07); }
    .odk-header h1 { font-size: clamp(1.65rem,4vw,2.35rem); color: #FFFFFF; margin: 0 0 .3rem; letter-spacing: -1.2px; }
    .odk-header p { color: #D8F0F2; font-size: 1rem; margin: 0; }
    [data-testid="stMetric"] { background: #fff; border: 1px solid #DCE7ED;
      border-radius: 14px; padding: 1.05rem; border-top: 3px solid #149B8F; box-shadow: 0 3px 10px rgba(18,51,68,.045); }
    [data-testid="stMetricValue"] { color: #163746; font-weight: 700; letter-spacing: -.6px; }
    [data-testid="stMetricLabel"] { color: #486576; font-weight: 500; }
    [data-testid="stTabs"] [role="tablist"] { flex-wrap: wrap; min-width: 0; background: #fff; border: 1px solid #DCE7ED;
      border-radius: 13px; gap: 2px; padding: 5px; overflow-x: auto; margin-bottom: .8rem; }
    [data-testid="stTabs"] [role="tab"] { border-radius: 8px; padding: .65rem .9rem; font-weight: 600; }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] { color: #07665D; background: #E1F4F0; }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] { display: none; }
    [data-testid="stVerticalBlockBorderWrapper"], [data-testid="stVerticalBlock"][style*="border"] { background: #fff; border-radius: 14px; }
    [data-testid="stPlotlyChart"] { background: #fff; border-radius: 10px; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { opacity: .96; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #C2D8E0 !important; }
    [data-testid="stHeading"] h3 { letter-spacing: -.4px; }
    [data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; }
    div[data-testid="stDownloadButton"] button { border-radius: 9px; font-weight: 600; }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: 0; }
    [data-testid="stMetricLabel"] p { white-space: normal; overflow-wrap: anywhere; }
    [data-testid="stPlotlyChart"] { min-width: 0; max-width: 100%; }
    [data-testid="stDataFrame"] { max-width: 100%; }
    [data-testid="stTabs"] [role="tab"] { min-height: 44px; white-space: normal; }
    @media (max-width: 900px) {
      [data-testid="stMainBlockContainer"] { padding-left: 1.2rem; padding-right: 1.2rem; }
      [data-testid="stTabs"] [role="tab"] { padding: .5rem .65rem; }
    }
    @media (max-width: 700px) {
      [data-testid="stMainBlockContainer"] { padding: 3.3rem .85rem 2rem; }
      .odk-header { padding: 1rem 1.05rem; border-radius: 14px; }
      .odk-header h1 { font-size: 1.8rem; }
      .odk-header p { font-size: .9rem; }
      [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .7rem !important; min-width: 0; }
      [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex: 1 1 100% !important; width: 100% !important; min-width: 0 !important; }
      .st-key-overview_kpis [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex: 1 1 calc(50% - .7rem) !important; width: calc(50% - .7rem) !important; }
      [data-testid="stMetric"] { padding: .75rem; border-radius: 10px; }
      [data-testid="stMetricValue"] { font-size: 1.45rem; }
      [data-testid="stTabs"] [role="tablist"] { display: flex; flex-wrap: wrap !important; gap: 3px; overflow-x: visible; padding: 4px; }
      [data-testid="stTabs"] [role="tab"] { flex: 1 1 auto; min-height: 44px; padding: .45rem .5rem; font-size: .82rem; }
      [data-testid="stTabs"] [data-baseweb="tab-border"] { display: none; }
      [data-testid="stButton"] button, [data-testid="stDownloadButton"] button { min-height: 44px; width: 100%; }
    }
</style>
"""

BRAND = '<div class="odk-brand"><div class="odk-mark">OD</div><div class="odk-brand-name">OpenDataKit</div></div>'
HEADER = '<div class="odk-header"><h1>OpenDataKit</h1><p>Data preparation, visual exploration and advanced analysis.</p></div>'
