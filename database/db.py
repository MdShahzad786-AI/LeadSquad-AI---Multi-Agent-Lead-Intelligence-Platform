"""
Database Connection & Session Management
Supports SQLite (local file) and PostgreSQL, handling thread-safety and connection pooling.
"""
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base
from contextlib import contextmanager
from config.settings import settings

# Configure SQLite connect_args for multithreaded Streamlit/FastAPI apps
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,
    future=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

Base = declarative_base()

def init_db():
    """Initializes all database tables, applies safe column migrations, and seeds initial demo data if empty."""
    import database.models  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Safe lightweight migration for existing SQLite databases missing user_id
    try:
        insp = inspect(engine)
        for tbl in ("businesses", "website_audits", "leads", "email_drafts", "campaigns"):
            if insp.has_table(tbl):
                cols = [c["name"] for c in insp.get_columns(tbl)]
                if "user_id" not in cols:
                    with engine.begin() as conn:
                        conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN user_id INTEGER"))
    except Exception:
        pass


def seed_demo_data_if_empty():
    """Seeds realistic Demo Mode leads, audits, and an approved draft when the database is freshly created."""
    from database.models import Business, WebsiteVerification, WebsiteAudit, Lead, EmailDraft, Campaign
    db = SessionLocal()
    try:
        if db.query(Business).count() > 0:
            return

        # 1. No-website business (Category A)
        b1 = Business(
            user_id=None,
            place_id="demo_osm_royal_food_sambalpur",
            name="Royal Food Junction",
            category="Restaurants",
            address="Motijharan Rd, Sambalpur, Odisha 768001, India",
            city="Sambalpur",
            country="India",
            phone="+91 94370 11223",
            website_url=None,
            maps_url="https://www.google.com/maps/search/?api=1&query=Royal+Food+Junction+Sambalpur",
            rating=4.7,
            review_count=128,
            discovery_source="free_public_search",
        )
        db.add(b1)
        db.flush()
        db.add(WebsiteVerification(
            business_id=b1.id,
            status="NO_WEBSITE_FOUND",
            verified_url=None,
            ssl_valid=False,
            verification_source="direct_probe",
        ))
        l1 = Lead(
            user_id=None,
            business_id=b1.id,
            agency_service="Website Design & Development",
            classification_category="Category A: Businesses Without Websites",
            lead_score=94.0,
            priority="High Priority",
            qualification_reason="Rated High Priority (94.0/100) for 'Website Design & Development'. No website found; prime candidate for full website design & development.",
            potential_services=["Website Design & Development", "Local SEO Setup"],
            confidence_level=0.92,
            lead_status="Draft Created",
        )
        db.add(l1)
        db.flush()
        db.add(EmailDraft(
            user_id=None,
            lead_id=l1.id,
            business_id=b1.id,
            recipient_email=None,
            subject="Website opportunity for Royal Food Junction",
            body_text=(
                "Hi Royal Food Junction Team,\n\n"
                "I came across Royal Food Junction while researching local Restaurants businesses in Sambalpur.\n\n"
                "I noticed your active presence and positive customer feedback (128 reviews), but couldn't find an official website for your business.\n\n"
                "Having a fast, mobile-friendly website would help prospective customers discover your menu, hours, and contact you directly.\n\n"
                "Would you be open to a quick 5-minute chat or seeing a few tailored ideas for Royal Food Junction?\n\n"
                "Best regards,\nLeadSquad AI Demo"
            ),
            draft_status="Draft",
        ))

        # 2. Existing website with technical/SEO issues (Category B)
        b2 = Business(
            user_id=None,
            place_id="demo_web_brightsmile_dental_dubai",
            name="BrightSmile Dental Clinic",
            category="Dental Clinics",
            address="Al Wasl Road, Jumeirah, Dubai, UAE",
            city="Dubai",
            country="UAE",
            phone="+971 4 344 8890",
            website_url="https://brightsmile-demo.example.com",
            maps_url="https://www.google.com/maps/search/?api=1&query=BrightSmile+Dental+Clinic+Dubai",
            rating=4.6,
            review_count=94,
            discovery_source="free_public_search",
        )
        db.add(b2)
        db.flush()
        db.add(WebsiteVerification(
            business_id=b2.id,
            status="WEBSITE_AVAILABLE",
            verified_url="https://brightsmile-demo.example.com",
            http_status_code=200,
            ssl_valid=True,
            response_time_ms=840.0,
            verification_source="direct_probe",
        ))
        db.add(WebsiteAudit(
            user_id=None,
            business_id=b2.id,
            website_status="AVAILABLE",
            performance_score=58.0,
            seo_score=64.0,
            accessibility_score=76.0,
            best_practices_score=72.0,
            mobile_friendly=False,
            has_ssl=True,
            has_meta_title=True,
            has_meta_description=False,
            has_h1=True,
            has_viewport=False,
            has_schema_markup=False,
            has_sitemap=False,
            has_contact_form=True,
            top_problems=[
                "Missing mobile viewport meta tag affecting mobile usability",
                "Missing meta description tag for search engine snippets",
                "Mobile performance score (58/100) below recommended threshold",
            ],
            recommendations=[
                "Add responsive viewport tag and optimize hero image compression",
                "Add unique meta description and LocalBusiness JSON-LD schema",
            ],
            tested_device="mobile",
        ))
        db.add(Lead(
            user_id=None,
            business_id=b2.id,
            agency_service="Website Redesign",
            classification_category="Category B: Businesses With Websites Needing Improvement",
            lead_score=82.0,
            priority="High Priority",
            qualification_reason="Rated High Priority (82.0/100) for 'Website Redesign'. Existing website shows mobile viewport and SEO metadata gaps.",
            potential_services=["Website Redesign", "SEO Services"],
            confidence_level=0.88,
            lead_status="Qualified",
        ))

        db.add(Campaign(
            user_id=None,
            name="Restaurants, Dental Clinics — Demo Workspace",
            target_location="Sambalpur / Dubai",
            agency_service="Website Design & Development",
            categories=["Restaurants", "Dental Clinics"],
            search_radius_km=10.0,
            target_lead_count=10,
            leads_discovered=2,
            leads_qualified=2,
            status="Completed",
        ))
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

def get_db():
    """Generator for transactional database sessions. Used as standard FastAPI dependency."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

@contextmanager
def get_db_context():
    """Context manager for transactional database sessions (used with `with get_db_context() as db:`)."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
