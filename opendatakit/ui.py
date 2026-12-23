"""Shared UI styles for the Streamlit dashboard."""

STYLE = """
<style>
    .stApp { background: #F3F6FA; }
    [data-testid="stMainBlockContainer"] { max-width: 1500px; padding-top: 1.8rem; }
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
    .odk-header { padding: 1.7rem 1.9rem; border: 1px solid #183E50;
      border-radius: 18px; background: linear-gradient(115deg,#12364B 15%,#075D62 100%);
      margin-bottom: 0.4rem; box-shadow: 0 4px 15px rgba(18,51,68,.07); }
    .odk-header h1 { font-size: clamp(1.7rem,4vw,2.5rem); color: #FFFFFF; margin: 0 0 .3rem; letter-spacing: -1.2px; }
    .odk-header p { color: #D8F0F2; font-size: 1rem; margin: 0; }
    [data-testid="stMetric"] { background: #fff; border: 1px solid #DCE7ED;
      border-radius: 14px; padding: 1.05rem; border-top: 3px solid #149B8F; box-shadow: 0 3px 10px rgba(18,51,68,.045); }
    [data-testid="stMetricValue"] { color: #163746; font-weight: 700; letter-spacing: -.6px; }
    [data-testid="stMetricLabel"] { color: #486576; font-weight: 500; }
    [data-testid="stTabs"] [role="tablist"] { background: #fff; border: 1px solid #DCE7ED;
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
    @media (max-width: 700px) { .odk-header { padding: 1rem; } [data-testid="stMetric"] { padding: .65rem; } }
</style>
"""

BRAND = '<div class="odk-brand"><div class="odk-mark">OD</div><div class="odk-brand-name">OpenDataKit</div></div>'
HEADER = '<div class="odk-header"><h1>OpenDataKit</h1><p>Clean your data, discover patterns and compare performance.</p></div>'
