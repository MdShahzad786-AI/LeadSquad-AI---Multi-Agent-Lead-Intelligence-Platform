"""
SCOUT - Autonomous AI Lead Generation & Business Intelligence SaaS Dashboard
Streamlit-based Control Center for Agency Lead Discovery, Verification, Audits, Scoring, and Outreach.
"""
import sys
from pathlib import Path

# Ensure project root is in sys.path regardless of execution directory
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import pandas as pd
from datetime import datetime, date, timezone, timedelta
from config.settings import settings
from database.db import get_db_context, init_db
from database.models import (
    Business, Lead, WebsiteAudit, EmailDraft, ApiUsageLog, Campaign
)
from database.repositories import (
    BusinessRepository, LeadRepository, AuditRepository, EmailRepository, ApiUsageRepository,
    CampaignRepository, CRMNoteRepository
)
from workflows.pipeline import ScoutPipeline
from workflows.scheduler import ScoutScheduler
from agents.followup_agent import FollowUpAgent
from agents.chat_agent import ChatAssistantAgent
from agents.email_agent import PersonalizedEmailAgent

# Page Configuration
st.set_page_config(
    page_title="SCOUT | Autonomous AI Lead Intelligence",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom High-End Styling
st.markdown("""
<style>
    /* Metric Cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.05) 0%, rgba(255, 255, 255, 0.02) 100%);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    }
    
    /* Custom Badges */
    .badge-high {
        background-color: #10b981;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.8rem;
    }
    .badge-medium {
        background-color: #f59e0b;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.8rem;
    }
    .badge-low {
        background-color: #6b7280;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.8rem;
    }
    .badge-no-web {
        background-color: #ef4444;
        color: white;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.8rem;
    }

    /* Cards */
    .lead-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)

# Ensure Database is Initialized
init_db()

# Sidebar Navigation
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/compass--v1.png", width=64)
    st.title("SCOUT")
    st.caption("Autonomous AI Lead Generation Agent")
    st.divider()

    menu = st.radio(
        "Navigation",
        [
            "📊 Dashboard Overview",
            "🤖 AI Assistant",
            "🔍 Find Leads (Discovery)",
            "📋 Lead CRM Pipeline",
            "🔬 Website Audits",
            "✉️ Email Outreach Drafts",
            "🔄 Follow-up Manager",
            "⚙️ Settings & API Status"
        ],
        index=0
    )
    
    st.divider()
    # Agency Profile info
    st.write(f"🏢 **Agency**: {settings.AGENCY_NAME}")
    st.write(f"👤 **Sender**: {settings.SENDER_NAME}")
    
    # Places API Status
    places_configured = bool(settings.GOOGLE_PLACES_API_KEY and not settings.GOOGLE_PLACES_API_KEY.startswith("your_"))
    if places_configured:
        st.success("🟢 Google Places: Live API")
    else:
        st.info("🟡 Google Places: Sandbox Mode")


# -------------------------------------------------------------
# 1. DASHBOARD OVERVIEW
# -------------------------------------------------------------
if menu == "📊 Dashboard Overview":
    st.header("Executive Lead Generation Dashboard")
    st.write("Real-time intelligence on discovered businesses, qualified opportunities, and client acquisition pipeline.")

    with get_db_context() as db:
        all_businesses = BusinessRepository.list_all(db, limit=1000)
        all_leads = LeadRepository.list_leads(db, limit=1000)
        all_drafts = EmailRepository.list_drafts(db, limit=1000)
        api_stats = ApiUsageRepository.get_stats(db)

        # High-level Metrics Row
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Discovered Businesses", len(all_businesses))
        high_priority = sum(1 for l in all_leads if l.priority == "High Priority")
        col2.metric("High-Priority Leads", high_priority)
        no_web_leads = sum(1 for l in all_leads if "Without Websites" in (l.classification_category or "") or "Category A" in (l.classification_category or ""))
        col3.metric("No-Website Leads", no_web_leads)
        col4.metric("Outreach Drafts", len(all_drafts))

        st.divider()

        # Top Prospects Table
        st.subheader("🔥 Top High-Scoring Prospects")
        if all_leads:
            lead_rows = []
            for lead in all_leads[:8]:
                biz = lead.business
                lead_rows.append({
                    "Business Name": biz.name if biz else "Unknown",
                    "Category": biz.category if biz else "-",
                    "City": biz.city if biz else "-",
                    "Website Status": "No Website" if not (biz and biz.website_url) else "Has Website",
                    "Lead Score": f"{lead.lead_score}/100",
                    "Priority": lead.priority,
                    "Target Service": lead.agency_service,
                    "Status": lead.lead_status
                })
            st.dataframe(pd.DataFrame(lead_rows), use_container_width=True)
        else:
            st.info("No leads discovered yet. Go to **Find Leads** in the sidebar to run your first discovery search!")

        # API & Quota Monitor
        st.divider()
        st.subheader("📡 API Consumption & Activity Log")
        c1, c2, c3 = st.columns(3)
        c1.metric("Google Places Calls", api_stats.get("google_places", 0))
        c2.metric("PageSpeed Audits", api_stats.get("google_pagespeed", 0))
        c3.metric("AI / OpenAI Calls", api_stats.get("openai", 0))


# -------------------------------------------------------------
# 2. AI NATURAL LANGUAGE OPERATOR ASSISTANT
# -------------------------------------------------------------
elif menu == "🤖 AI Assistant":
    st.header("🤖 SCOUT AI Natural Language Operator Assistant")
    st.write("Command your autonomous lead generation agent using plain conversational English. Discover leads, filter your CRM, generate deliverables, and execute safe gated outreach.")

    chat_agent = ChatAssistantAgent()

    # Initialize Session States
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {
                "role": "assistant",
                "content": (
                    "👋 **Hello! I am SCOUT, your Autonomous Lead Intelligence & Sales Assistant.**\n\n"
                    "You can command me in plain English! Try asking:\n"
                    "- 🔍 `Find 10 restaurants in Dubai without a website`\n"
                    "- 📊 `Show me leads with score > 80`\n"
                    "- ✉️ `Send email to lead #1` *(Enforces human confirmation safety gate)*\n"
                    "- 📥 `Export all dentists to CSV`\n"
                    "- 📈 `What were the results of the last discovery run?`"
                )
            }
        ]
    if "pending_action" not in st.session_state:
        st.session_state.pending_action = None

    # Quick Suggestion Actions
    st.markdown("##### ⚡ Quick Operator Actions")
    p1, p2, p3, p4 = st.columns(4)
    quick_prompt = None
    if p1.button("🔎 Find 10 Dubai Restaurants", use_container_width=True):
        quick_prompt = "Find 10 restaurants in Dubai without a website"
    if p2.button("🎯 Show Leads with Score > 75", use_container_width=True):
        quick_prompt = "Show me leads with score > 75"
    if p3.button("📥 Export Leads to CSV", use_container_width=True):
        quick_prompt = "Export all leads to CSV"
    if p4.button("📊 System Status & Overview", use_container_width=True):
        quick_prompt = "What is the system status and overview?"

    st.divider()

    # Display Pending Confirmation Notice if active
    if st.session_state.pending_action:
        st.warning(
            f"⚠️ **Pending Confirmation Required:** "
            f"Send outreach email to Lead #{st.session_state.pending_action.get('lead_id')} "
            f"({st.session_state.pending_action.get('business_name')}).\n\n"
            f"Type **'Confirm'** or **'Yes'** to transmit, or **'Cancel'** to abort."
        )

    # Render Chat History
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat Input Box
    user_input = st.chat_input("Ask SCOUT anything, or issue an agency command...")
    prompt_to_process = quick_prompt or user_input

    if prompt_to_process:
        # Add user message
        st.session_state.chat_messages.append({"role": "user", "content": prompt_to_process})

        with get_db_context() as db:
            result = chat_agent.handle_message(
                db=db,
                message=prompt_to_process,
                pending_action=st.session_state.pending_action
            )
            # Update pending action
            st.session_state.pending_action = result.get("pending_action")
            # Append assistant response
            st.session_state.chat_messages.append({
                "role": "assistant",
                "content": result.get("response", "Done.")
            })

        st.rerun()

    # Clear chat button at bottom
    if len(st.session_state.chat_messages) > 1:
        if st.button("🧹 Clear Chat History"):
            st.session_state.chat_messages = [st.session_state.chat_messages[0]]
            st.session_state.pending_action = None
            st.rerun()


# -------------------------------------------------------------
# 3. FIND LEADS (DISCOVERY AGENT WORKFLOW)
# -------------------------------------------------------------
elif menu == "🔍 Find Leads (Discovery)":
    st.header("Search & Discover Local Leads")
    st.write("Configure your target geography and agency capabilities to trigger autonomous lead discovery and audits.")

    with st.form("lead_discovery_form"):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### 1. Target Geography & Website Status")
            target_city = st.text_input(
                "Target Location (City, Area, Country)*",
                value="",
                placeholder="Select your location (e.g. Dubai, New York, London...)"
            )
            website_status_option = st.selectbox(
                "Filter by Website Status*",
                [
                    "No Website",
                    "Website with Technical Issues",
                    "Modern Website",
                    "All Leads"
                ],
                index=0,
                help="Choose which type of businesses to discover and generate leads for."
            )
            search_radius = st.slider("Search Radius (km)", min_value=2.0, max_value=50.0, value=10.0, step=1.0)
            lead_limit = st.slider("Number of Leads to Discover", min_value=3, max_value=50, value=10, step=1)

        with col2:
            st.markdown("### 2. Agency Offerings & Categories")
            service_option = st.selectbox(
                "Primary Agency Service*",
                [
                    "Website Design & Development",
                    "Technical SEO & Speed Optimization",
                    "Local SEO & Google Maps Ranking",
                    "Google Ads & PPC Campaigns",
                    "Conversion Rate Optimization (CRO)",
                    "Custom Service..."
                ]
            )
            if service_option == "Custom Service...":
                selected_service = st.text_input("Enter Custom Agency Service", value="E-commerce Web Development")
            else:
                selected_service = service_option

            categories = st.multiselect(
                "Target Business Categories",
                [
                    "Restaurants",
                    "Gyms and Fitness Centers",
                    "Dentists and Clinics",
                    "Hotels",
                    "Salons and Spas",
                    "Real Estate Agencies",
                    "Retail Stores",
                    "Automotive Businesses"
                ],
                default=["Dentists and Clinics", "Restaurants", "Gyms and Fitness Centers"]
            )

        with st.expander("Advanced Quality Filters (Optional)"):
            c_f1, c_f2 = st.columns(2)
            min_rating = c_f1.slider("Minimum Google Rating", 0.0, 5.0, 0.0, 0.1)
            min_reviews = c_f2.number_input("Minimum Review Count", min_value=0, value=0)

        submit_search = st.form_submit_button("🚀 Start Autonomous Lead Discovery", use_container_width=True)

    if submit_search:
        if not target_city or not target_city.strip():
            st.error("⚠️ Please select your location first (e.g. 'Dubai, UAE' or 'New York, USA').")
        else:
            progress_bar = st.progress(0.0)
            status_text = st.empty()

            def progress_cb(msg: str, pct: float):
                progress_bar.progress(pct)
                status_text.write(f"🔄 **{msg}**")

            with get_db_context() as db:
                pipeline = ScoutPipeline()
                with st.spinner("SCOUT agents executing discovery and analysis..."):
                    result = pipeline.run_pipeline(
                        db=db,
                        location=target_city.strip(),
                        agency_service=selected_service,
                        categories=categories,
                        total_limit=lead_limit,
                        min_rating=min_rating if min_rating > 0 else None,
                        min_reviews=min_reviews if min_reviews > 0 else None,
                        website_status_filter=website_status_option,
                        progress_callback=progress_cb
                    )

                st.success(f"Discovery Complete! Filter applied: **{website_status_option}**. Discovered {len(result['leads'])} matching leads in {target_city.strip()}.")
                
                # Show summary stats
                sc1, sc2, sc3 = st.columns(3)
                sc1.metric("Matching Qualified Leads", len(result['leads']))
                sc2.metric("High Priority Leads", result['high_priority_count'])
                sc3.metric("Website Filter", website_status_option)

                # Preview matching leads
                if result['leads']:
                    st.markdown("#### 🎯 Newly Discovered Prospects")
                    for lead in result['leads']:
                        biz = getattr(lead, "business", None)
                        biz_name = biz.name if biz else "Local Business"
                        biz_cat = biz.category if biz and biz.category else "Local Business"
                        biz_web = f"Website: {biz.website_url}" if (biz and biz.website_url) else "🚫 No Website"
                        st.markdown(f"- **{biz_name}** ({biz_cat}) — Score: **{lead.lead_score}/100** ({lead.priority}) | 🌐 {biz_web}")


# -------------------------------------------------------------
# 3. LEAD CRM PIPELINE
# -------------------------------------------------------------
elif menu == "📋 Lead CRM Pipeline":
    st.header("Lead CRM & Opportunity Pipeline")
    st.write("Manage discovered prospects, update outreach statuses, and inspect scoring breakdowns.")

    with get_db_context() as db:
        # Dynamic distinct cities and categories from database
        distinct_cities = BusinessRepository.get_distinct_cities(db)
        distinct_categories = BusinessRepository.get_distinct_categories(db)

        # Row 1: Target Location, Category, Website Type, and Timeframe Filters
        r1_col1, r1_col2, r1_col3, r1_col4 = st.columns(4)

        date_filter_mode = r1_col1.selectbox(
            "🕒 Date & Time Filter*",
            [
                "Last 24 Hours (Today)",
                "Select Specific Date (Calendar 📅)",
                "Custom Date Range (From - To)",
                "Last 7 Days",
                "Last 30 Days",
                "All Time (All Leads)"
            ],
            index=0,
            help="Filter leads discovered today, pick an exact calendar day, custom range, or all time."
        )

        chosen_target_date = None
        chosen_start_date = None
        chosen_end_date = None
        selected_hours = None

        if date_filter_mode == "Last 24 Hours (Today)":
            selected_hours = 24
        elif date_filter_mode == "Last 7 Days":
            selected_hours = 168
        elif date_filter_mode == "Last 30 Days":
            selected_hours = 720
        elif date_filter_mode == "All Time (All Leads)":
            selected_hours = None
        elif date_filter_mode == "Select Specific Date (Calendar 📅)":
            chosen_target_date = r1_col1.date_input(
                "📅 Select Date",
                value=datetime.now(timezone.utc).date(),
                help="View leads discovered on this specific calendar date"
            )
        elif date_filter_mode == "Custom Date Range (From - To)":
            range_val = r1_col1.date_input(
                "📅 Select Date Range",
                value=(
                    (datetime.now(timezone.utc) - timedelta(days=7)).date(),
                    datetime.now(timezone.utc).date()
                ),
                help="Pick start and end date"
            )
            if isinstance(range_val, (list, tuple)) and len(range_val) == 2:
                chosen_start_date, chosen_end_date = range_val[0], range_val[1]
            elif isinstance(range_val, (list, tuple)) and len(range_val) == 1:
                chosen_start_date = range_val[0]

        selected_location = r1_col2.selectbox(
            "📍 Location / City*",
            ["All Locations"] + distinct_cities,
            index=0,
            help="Filter leads by specific target city or location."
        )

        selected_category = r1_col3.selectbox(
            "🏷️ Business Category*",
            ["All Categories"] + distinct_categories,
            index=0,
            help="Filter leads by industry (e.g. Restaurants, Dentists, Gyms)."
        )

        selected_website_filter = r1_col4.selectbox(
            "🌐 Website Status*",
            ["All Leads", "No Website", "Website with Technical Issues", "Modern Website"],
            index=0,
            help="Filter by whether business has no website, technical issues, or modern website."
        )

        # Row 2: Priority, Status, Search, and Min Score
        r2_col1, r2_col2, r2_col3, r2_col4 = st.columns(4)
        priority_filter = r2_col1.selectbox("Filter by Priority", ["All", "High Priority", "Medium Priority", "Low Priority"])
        status_filter = r2_col2.selectbox("Filter by Status", ["All", "New", "Qualified", "Draft Created", "Approved", "Contacted", "Won", "Lost"])
        search_query = r2_col3.text_input("🔍 Search Business Name", "")
        min_score = r2_col4.slider("Min Lead Score", 0, 100, 0)

        # Fetch leads from repository with all filters applied
        leads = LeadRepository.list_leads(
            db=db,
            city=selected_location if selected_location != "All Locations" else None,
            category=selected_category if selected_category != "All Categories" else None,
            priority=priority_filter if priority_filter != "All" else None,
            status=status_filter if status_filter != "All" else None,
            min_score=min_score if min_score > 0 else None,
            since_hours=selected_hours,
            target_date=chosen_target_date,
            start_date=chosen_start_date,
            end_date=chosen_end_date,
            limit=300
        )

        # Website status filtering
        if selected_website_filter != "All Leads":
            if selected_website_filter == "No Website":
                leads = [l for l in leads if not (l.business and l.business.website_url) or "Without Websites" in (l.classification_category or "") or "Category A" in (l.classification_category or "")]
            elif selected_website_filter == "Website with Technical Issues":
                leads = [l for l in leads if l.business and l.business.website_url and ("Technical" in (l.classification_category or "") or "Category B" in (l.classification_category or ""))]
            elif selected_website_filter == "Modern Website":
                leads = [l for l in leads if l.business and l.business.website_url and ("Modern" in (l.classification_category or "") or "Category C" in (l.classification_category or ""))]

        if search_query:
            leads = [l for l in leads if l.business and search_query.lower() in l.business.name.lower()]

        # High-level CRM Metrics Bar
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        total_crm_leads = db.query(Lead).count()
        leads_today_count = db.query(Lead).filter(Lead.created_at >= (now_utc - timedelta(hours=24))).count()

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Matching Leads Shown", len(leads))
        k2.metric("Discovered Today (24h)", leads_today_count)
        k3.metric("Selected Location", selected_location if selected_location != "All Locations" else "All")
        k4.metric("Selected Category", selected_category if selected_category != "All Categories" else "All")

        if chosen_target_date:
            date_display_text = f"📅 Date: `{chosen_target_date}`"
            selected_time_label = f"Date: {chosen_target_date}"
        elif chosen_start_date and chosen_end_date:
            date_display_text = f"📅 Dates: `{chosen_start_date}` to `{chosen_end_date}`"
            selected_time_label = f"Dates: {chosen_start_date} to {chosen_end_date}"
        else:
            date_display_text = f"🕒 Timeframe: `{date_filter_mode}`"
            selected_time_label = date_filter_mode

        st.caption(f"Showing **{len(leads)}** leads for {date_display_text} | Location: `{selected_location}` | Category: `{selected_category}` (Total stored in CRM: **{total_crm_leads}**)")

        if not leads:
            st.info(f"ℹ️ No leads found matching the selected filters ({selected_time_label}, {selected_location}, {selected_category}). Try switching to **'All Time (All Leads)'** or run **'Find Leads'** to discover new prospects.")

        # Display Leads in Interactive Cards & Table
        for lead in leads:
            biz = lead.business
            # Time badge formatting
            time_badge = "⚪ Discovered: Stored in CRM"
            if lead.created_at:
                lead_dt = lead.created_at.replace(tzinfo=None) if hasattr(lead.created_at, "replace") else lead.created_at
                diff = now_utc - lead_dt
                hours_ago = int(diff.total_seconds() // 3600)
                mins_ago = int((diff.total_seconds() % 3600) // 60)
                if hours_ago < 1:
                    time_badge = f"🟢 Discovered: Just now ({max(1, mins_ago)} min ago)"
                elif hours_ago < 24:
                    time_badge = f"🟢 Discovered Today ({hours_ago}h ago) — {lead_dt.strftime('%b %d, %H:%M UTC')}"
                elif hours_ago < 48:
                    time_badge = f"🟡 Discovered Yesterday — {lead_dt.strftime('%b %d, %H:%M UTC')}"
                else:
                    days_ago = hours_ago // 24
                    time_badge = f"⚪ Discovered {days_ago} days ago — {lead_dt.strftime('%Y-%m-%d')}"

            # Website status badge
            if not biz.website_url or "Without Websites" in (lead.classification_category or "") or "Category A" in (lead.classification_category or ""):
                web_badge = '<span style="background-color: #ef444420; color: #f87171; border: 1px solid #ef444450; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">🚫 No Website</span>'
            elif "Modern" in (lead.classification_category or ""):
                web_badge = '<span style="background-color: #10b98120; color: #34d399; border: 1px solid #10b98150; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">🚀 Modern Website</span>'
            else:
                web_badge = '<span style="background-color: #f59e0b20; color: #fbbf24; border: 1px solid #f59e0b50; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">⚠️ Website with Technical Issues</span>'

            # Fetch draft if exists
            draft = EmailRepository.get_by_lead_id(db, lead.id)
            has_draft = bool(draft is not None)
            is_approved = lead.lead_status in ("Approved", "Draft Created", "Contacted", "Won")
            is_rejected = lead.lead_status == "Lost"

            if is_approved and has_draft:
                approval_badge = '<span style="background-color: #10b98125; color: #34d399; border: 1px solid #10b98160; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">✅ Approved (Draft Ready)</span>'
            elif is_rejected:
                approval_badge = '<span style="background-color: #ef444425; color: #f87171; border: 1px solid #ef444460; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">❌ Rejected</span>'
            else:
                approval_badge = '<span style="background-color: #eab30825; color: #facc15; border: 1px solid #eab30860; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">⏳ Pending Approval (No Draft Yet)</span>'

            with st.container():
                st.markdown(f"""
                <div class="lead-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <h4 style="margin: 0;">{biz.name}</h4>
                        <div>
                            {approval_badge}
                            {web_badge}
                            <span class="{'badge-high' if lead.priority == 'High Priority' else ('badge-medium' if lead.priority == 'Medium Priority' else 'badge-low')}">{lead.priority} ({lead.lead_score}/100)</span>
                        </div>
                    </div>
                    <div style="margin: 6px 0; font-size: 0.85rem; color: #38bdf8; font-weight: 500;">
                        {time_badge}
                    </div>
                    <p style="margin: 6px 0; color: #a0aec0; font-size: 0.9rem;">
                        📍 <strong>Location:</strong> {biz.city or 'N/A'} ({biz.address or 'No address'}) | 🏷️ <strong>Category:</strong> {biz.category or 'General'} | ⭐ {biz.rating or 'N/A'} ({biz.review_count} reviews) | 📞 {biz.phone or 'No phone'}
                    </p>
                    <p style="margin: 6px 0; font-size: 0.95rem;">
                        <strong>Classification:</strong> {lead.classification_category}
                    </p>
                    <p style="margin: 6px 0; font-size: 0.9rem; color: #cbd5e1;">
                        <em>{lead.qualification_reason}</em>
                    </p>
                </div>
                """, unsafe_allow_html=True)

                # Approval & Action Controls
                btn_col1, btn_col2, btn_col3, btn_col4 = st.columns([3, 2, 2, 2])
                with btn_col1:
                    if not is_approved and not is_rejected:
                        if st.button("✅ Approve & Write Email Draft", key=f"app_btn_{lead.id}", type="primary"):
                            with st.spinner(f"AI Email Outreach Agent drafting tailored email for {biz.name}..."):
                                email_agent = PersonalizedEmailAgent()
                                new_draft = email_agent.generate_draft(db, lead)
                                LeadRepository.update_status(db, lead.id, "Draft Created")
                            st.success(f"✅ Lead '{biz.name}' approved! Personalized email draft has been generated.")
                            st.rerun()
                    elif is_approved:
                        if st.button("🔄 Rewrite Email Draft", key=f"redraft_btn_{lead.id}"):
                            with st.spinner(f"AI Email Outreach Agent rewriting draft for {biz.name}..."):
                                email_agent = PersonalizedEmailAgent()
                                new_draft = email_agent.generate_draft(db, lead)
                            st.success(f"Email draft regenerated for '{biz.name}'!")
                            st.rerun()
                    elif is_rejected:
                        if st.button("↩️ Re-Open Lead", key=f"reopen_btn_{lead.id}"):
                            LeadRepository.update_status(db, lead.id, "Qualified")
                            st.rerun()

                with btn_col2:
                    if not is_rejected:
                        if st.button("❌ Reject Lead", key=f"rej_btn_{lead.id}"):
                            LeadRepository.update_status(db, lead.id, "Lost")
                            existing_draft = EmailRepository.get_by_lead_id(db, lead.id)
                            if existing_draft:
                                db.delete(existing_draft)
                                db.commit()
                            st.warning(f"Lead '{biz.name}' has been marked as Rejected.")
                            st.rerun()
                    else:
                        st.caption("Status: Rejected")

                with btn_col3:
                    if biz.maps_url:
                        st.link_button("🗺️ Google Maps", biz.maps_url)

                with btn_col4:
                    if biz.website_url:
                        st.link_button("🌐 Visit Website", biz.website_url)
                    else:
                        st.caption("🚫 No Website Available")

                # If an email draft has been written for this approved lead, allow instant preview
                if draft:
                    with st.expander(f"✉️ View Generated Cold Email Draft ({biz.name})", expanded=False):
                        st.markdown(f"**Subject:** `{draft.subject}`")
                        st.text_area("Email Content", value=draft.body_text, height=180, key=f"crm_draft_preview_{draft.id}", disabled=True)
                        st.caption("💡 To edit and send via Gmail, open '✉️ Email Outreach Drafts' from the sidebar.")

                st.write("")

        # Export CSV Button
        if leads:
            csv_data = []
            for l in leads:
                b = l.business
                csv_data.append({
                    "Discovered Date": l.created_at.strftime('%Y-%m-%d %H:%M:%S') if l.created_at else "",
                    "Business Name": b.name if b else "",
                    "Location / City": b.city if b else "",
                    "Category": b.category if b else "",
                    "Phone": b.phone if b else "",
                    "Website": b.website_url if b else "No Website",
                    "Google Rating": b.rating if b else "",
                    "Review Count": b.review_count if b else "",
                    "Lead Score": l.lead_score,
                    "Priority": l.priority,
                    "Classification": l.classification_category,
                    "Service": l.agency_service,
                    "Status": l.lead_status
                })
            df_export = pd.DataFrame(csv_data)
            st.download_button(
                "📥 Export Leads to CSV",
                df_export.to_csv(index=False),
                file_name=f"scout_leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )


# -------------------------------------------------------------
# 5. WEBSITE AUDITS
# -------------------------------------------------------------
elif menu == "🔬 Website Audits":
    st.header("Technical Website Audits & Core Web Vitals")
    st.write("Detailed diagnostic observations, performance benchmarks, and verified SEO issues.")

    with get_db_context() as db:
        audits = db.query(WebsiteAudit).join(Business).order_by(WebsiteAudit.audited_at.desc()).limit(50).all()

        if not audits:
            st.info("No website audits recorded yet. Run a lead discovery search to automatically audit discovered business websites!")
        else:
            for audit in audits:
                biz = audit.business
                with st.expander(f"🔍 {biz.name} - {biz.website_url or 'URL'}", expanded=False):
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Performance", f"{audit.performance_score or 0}/100")
                    c2.metric("SEO Score", f"{audit.seo_score or 0}/100")
                    c3.metric("Accessibility", f"{audit.accessibility_score or 0}/100")
                    c4.metric("Best Practices", f"{audit.best_practices_score or 0}/100")

                    st.markdown("#### Top Verified Problems")
                    if audit.top_problems:
                        for prob in audit.top_problems:
                            st.write(f"- ⚠️ **{prob}**")
                    else:
                        st.write("No critical issues found.")

                    st.markdown("#### Recommended Solutions")
                    if audit.recommendations:
                        for rec in audit.recommendations:
                            st.write(f"- 💡 {rec}")

                    st.markdown("#### Technical Tags & Compliance")
                    t1, t2, t3, t4 = st.columns(4)
                    t1.write(f"**SSL / HTTPS**: {'✅ Yes' if audit.has_ssl else '❌ Missing'}")
                    t2.write(f"**Mobile Viewport**: {'✅ Yes' if audit.has_viewport else '❌ Missing'}")
                    t3.write(f"**H1 Heading**: {'✅ Yes' if audit.has_h1 else '❌ Missing'}")
                    t4.write(f"**Meta Description**: {'✅ Yes' if audit.has_meta_description else '❌ Missing'}")

                    t5, t6, t7, t8 = st.columns(4)
                    t5.write(f"**Schema.org JSON-LD**: {'✅ Found' if getattr(audit, 'has_schema_markup', False) else '❌ Missing'}")
                    t6.write(f"**XML Sitemap**: {'✅ Present' if getattr(audit, 'has_sitemap', False) else '❌ Missing'}")
                    t7.write(f"**Robots.txt**: {'✅ Present' if getattr(audit, 'has_robots_txt', False) else '❌ Missing'}")
                    t8.write(f"**OpenGraph Tags**: {'✅ Present' if getattr(audit, 'has_opengraph', False) else '❌ Missing'}")


# -------------------------------------------------------------
# 6. EMAIL OUTREACH DRAFTS
# -------------------------------------------------------------
elif menu == "✉️ Email Outreach Drafts":
    st.header("Personalized Client Outreach Drafts")
    st.write("Review, edit, and approve evidence-grounded cold outreach emails before dispatch.")

    with get_db_context() as db:
        drafts = EmailRepository.list_drafts(db, limit=50)

        if not drafts:
            st.info("ℹ️ No email drafts created yet. The AI Email Outreach Agent does NOT write any emails until you approve a lead! Go to '📋 Lead CRM Pipeline' and click '✅ Approve & Write Email Draft' on any lead to generate its outreach draft.")
        else:
            for draft in drafts:
                lead = draft.lead
                biz = lead.business if lead else None
                biz_name = biz.name if biz else "Business"

                with st.expander(f"✉️ Draft for: {biz_name} ({draft.draft_status})", expanded=(draft.draft_status == "Draft")):
                    st.write(f"**To:** {draft.recipient_email or 'Enter client email...'}")
                    
                    # Editable Subject & Body
                    new_subject = st.text_input("Subject Line", value=draft.subject, key=f"subj_{draft.id}")
                    new_body = st.text_area("Email Content", value=draft.body_text, height=220, key=f"body_{draft.id}")

                    col_save, col_approve = st.columns([1, 1])
                    with col_save:
                        if st.button("💾 Save Edits", key=f"save_{draft.id}"):
                            draft.subject = new_subject
                            draft.body_text = new_body
                            db.commit()
                            st.success("Draft saved successfully!")
                            st.rerun()

                    with col_approve:
                        if draft.draft_status == "Draft":
                            if st.button("✅ Approve for Sending", key=f"app_{draft.id}"):
                                draft.draft_status = "Approved"
                                if lead:
                                    lead.lead_status = "Approved"
                                db.commit()
                                st.success("Draft approved!")
                                st.rerun()
                        else:
                            st.info(f"Status: **{draft.draft_status}**")


# -------------------------------------------------------------
# 7. FOLLOW-UP MANAGER
# -------------------------------------------------------------
elif menu == "🔄 Follow-up Manager":
    st.header("Smart Follow-up Management & CRM Sequences")
    st.write("Track active client touchpoints, schedule non-repetitive follow-ups, and enforce automatic opt-out stops.")

    followup_agent = FollowUpAgent()

    with get_db_context() as db:
        active_leads = db.query(Lead).filter(
            Lead.lead_status.in_(["Approved", "Contacted", "Draft Created"])
        ).all()

        if not active_leads:
            st.info("No leads currently in outreach pipeline. Approve email drafts in CRM to schedule follow-ups!")
        else:
            for lead in active_leads:
                biz = lead.business
                draft = lead.email_drafts[0] if lead.email_drafts else None
                step = (draft.follow_up_count or 0) if draft else 0

                with st.expander(f"🔄 {biz.name} - Stage: {lead.lead_status} (Touches: {step}/2)", expanded=(step > 0)):
                    col_info, col_actions = st.columns([3, 2])

                    with col_info:
                        st.write(f"**Contact**: {biz.name} ({biz.phone or 'No phone'})")
                        st.write(f"**Target Service**: {lead.agency_service}")
                        st.write(f"**Current Status**: `{lead.lead_status}`")
                        if draft and draft.follow_up_suggested_date:
                            st.write(f"**Suggested Follow-up**: {draft.follow_up_suggested_date.strftime('%Y-%m-%d')}")

                    with col_actions:
                        if followup_agent.should_follow_up(lead):
                            if st.button(f"✉️ Draft Follow-up #{step + 1}", key=f"fu_btn_{lead.id}"):
                                followup_agent.generate_followup_message(db, lead)
                                st.success(f"Follow-up step #{step + 1} drafted!")
                                st.rerun()
                        else:
                            st.caption("Maximum follow-up touches reached (2/2).")

                        btn_c1, btn_c2 = st.columns(2)
                        with btn_c1:
                            if st.button("🎉 Won Deal", key=f"won_{lead.id}"):
                                LeadRepository.update_status(db, lead.id, "Won")
                                st.success("Lead marked as Won!")
                                st.rerun()
                        with btn_c2:
                            if st.button("⛔ Opt Out", key=f"opt_{lead.id}"):
                                LeadRepository.update_status(db, lead.id, "Unsubscribed")
                                st.info("Lead marked as Unsubscribed. Outreach ceased.")
                                st.rerun()


# -------------------------------------------------------------
# 8. SETTINGS & API CONFIGURATION
# -------------------------------------------------------------
elif menu == "⚙️ Settings & API Status":
    st.header("Platform Settings & API Credentials")
    st.write("Configure your external integrations and agency branding defaults.")

    st.subheader("🔑 API Key Status")
    k1, k2, k3 = st.columns(3)
    k1.write(f"**Google Places API**: {'✅ Configured' if (settings.GOOGLE_PLACES_API_KEY and not settings.GOOGLE_PLACES_API_KEY.startswith('your_')) else '🟡 Sandbox Mode'}")
    k2.write(f"**Google PageSpeed API**: {'✅ Configured' if (settings.GOOGLE_PAGESPEED_API_KEY and not settings.GOOGLE_PAGESPEED_API_KEY.startswith('your_')) else '⚪ Free Public Tier'}")
    k3.write(f"**OpenAI API**: {'✅ Configured' if (settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith('your_')) else '⚪ Heuristic Fallback'}")

    st.divider()
    st.subheader("🏢 Agency Profile")
    st.write(f"- **Agency Name**: {settings.AGENCY_NAME}")
    st.write(f"- **Website**: {settings.AGENCY_WEBSITE}")
    st.write(f"- **Sender Name**: {settings.SENDER_NAME}")
    st.write(f"- **Sender Email**: {settings.SENDER_EMAIL}")
    st.write(f"- **Database**: `{settings.DATABASE_URL}`")

    st.divider()
    st.subheader("⏱️ Autonomous Recurring Discovery Scheduler")
    st.write("Schedule recurring background discovery runs using APScheduler. SCOUT will autonomously uncover, audit, and score leads on a set schedule.")

    scheduler = ScoutScheduler()
    is_running = scheduler.scheduler.running

    status_col1, status_col2 = st.columns([3, 1])
    with status_col1:
        if is_running:
            st.success("🟢 **Background Scheduler Engine is Running**")
        else:
            st.info("⚪ **Background Scheduler Engine is Idle** (Starts automatically on first scheduled job)")

    with status_col2:
        if is_running:
            if st.button("⏹️ Pause Engine"):
                scheduler.shutdown(wait=False)
                st.rerun()
        else:
            if st.button("▶️ Start Engine"):
                scheduler.start()
                st.rerun()

    # Active Jobs Table
    jobs = scheduler.list_scheduled_jobs()
    st.markdown("##### 📅 Active Scheduled Discovery Jobs")
    if jobs:
        for job in jobs:
            c_job_info, c_job_btn = st.columns([4, 1])
            with c_job_info:
                st.write(f"• **{job['name']}** (ID: `{job['id']}`) - Next Run: `{job['next_run_time'] or 'Immediate'}`")
            with c_job_btn:
                if st.button("🗑️ Remove", key=f"rm_job_{job['id']}"):
                    scheduler.remove_job(job['id'])
                    st.success(f"Removed job `{job['id']}`")
                    st.rerun()
    else:
        st.caption("No recurring jobs currently scheduled.")

    # Add New Scheduled Job Form
    st.markdown("##### ➕ Schedule New Discovery Job")
    with st.form("schedule_job_form"):
        sc_col1, sc_col2 = st.columns(2)
        with sc_col1:
            sched_loc = st.text_input("Target Location", value="", placeholder="Select your location (e.g. Dubai, UAE)")
            sched_service = st.selectbox("Target Service", ["Web Design", "SEO Services", "Google Business Profile Optimization"])
            sched_cats = st.text_input("Categories (comma-separated)", value="restaurants, cafes")
        with sc_col2:
            sched_limit = st.number_input("Lead Limit per Run", min_value=3, max_value=30, value=10)
            sched_interval = st.selectbox("Frequency Interval", [6, 12, 24, 48, 168], format_func=lambda x: f"Every {x} hours" if x < 168 else "Weekly (168 hours)", index=2)
            default_loc_tag = (sched_loc.lower().split(',')[0].strip()) if sched_loc else "custom"
            sched_id = st.text_input("Job Identifier", value=f"sched_{default_loc_tag}_{sched_interval}h")

        if st.form_submit_button("🚀 Add Scheduled Recurring Run"):
            cat_list = [c.strip() for c in sched_cats.split(",") if c.strip()]
            job_info = scheduler.add_recurring_job(
                job_id=sched_id,
                location=sched_loc,
                service=sched_service,
                categories=cat_list,
                limit=sched_limit,
                hours_interval=sched_interval
            )
            st.success(f"✅ Recurring discovery scheduled successfully! Next run: {job_info.get('next_run_time')}")
            st.rerun()
