from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Iterable


@dataclass(frozen=True, slots=True)
class Scheme:
    slug: str
    title: str
    summary: str
    benefits: list[str]
    required_documents: list[str]
    official_link: str | None = None
    tags: list[str] = field(default_factory=list)
    eligibility: dict[str, object] = field(default_factory=dict)


NSP_PORTAL = "https://scholarships.gov.in/"
ENAM_PORTAL = "https://enam.gov.in/"
SOIL_HEALTH_PORTAL = "https://soilhealth.dac.gov.in/"
PMKISAN_PORTAL = "https://pmkisan.gov.in/"
PMFBY_PORTAL = "https://pmfby.gov.in/"
INDIA_SERVICES_PORTAL = "https://services.india.gov.in/"
INDIA_DBT_AGRI = "https://www.india.gov.in/direct-benefit-transfer-dbt-portal-agriculture-schemes"


def _slugify(parts: list[str]) -> str:
    return "-".join("".join(ch.lower() if ch.isalnum() else "-" for ch in p).strip("-") for p in parts).replace("--", "-")


def _student_schemes() -> list[Scheme]:
    """
    Real-world student scholarship categories that typically apply via NSP.
    We model them as separate entries to give richer results, while pointing
    to the official NSP portal for application.
    """
    schemes: list[Scheme] = []

    levels = [
        ("pre-matric", "Pre-Matric Scholarship", {"school"}, 14, 18),
        ("post-matric", "Post-Matric Scholarship", {"diploma", "graduate", "postgraduate"}, 17, 30),
        ("merit-cum-means", "Merit-cum-Means Scholarship", {"graduate", "postgraduate"}, 18, 30),
        ("top-class", "Top Class Education Scholarship", {"graduate", "postgraduate"}, 18, 30),
    ]

    groups = [
        ("sc", "SC"),
        ("st", "ST"),
        ("obc", "OBC"),
        ("ews", "EWS"),
        ("minority", "Minority"),
    ]

    income_caps = {
        "pre-matric": Decimal("250000"),
        "post-matric": Decimal("300000"),
        "merit-cum-means": Decimal("350000"),
        "top-class": Decimal("800000"),
    }

    for level_key, level_title, edu_levels, min_age, max_age in levels:
        for cat_key, cat_label in groups:
            slug = _slugify(["nsp", level_key, cat_key])
            schemes.append(
                Scheme(
                    slug=slug,
                    title=f"NSP {level_title} ({cat_label})",
                    summary="Apply through the National Scholarship Portal (NSP). Eligibility varies by scheme guidelines.",
                    benefits=[
                        "Scholarship amount/fee support (as per scheme)",
                        "Direct benefit transfer to bank account (where applicable)",
                    ],
                    required_documents=[
                        "Student enrollment proof",
                        "Income certificate",
                        "Aadhaar / identity proof",
                        "Bank account details",
                    ],
                    official_link=NSP_PORTAL,
                    tags=["education", "student", "scholarship", "nsp", level_key, cat_key],
                    eligibility={
                        "is_student": True,
                        "education_level": set(edu_levels),
                        "category": {cat_key} if cat_key in {"sc", "st", "obc", "ews"} else {"general", "obc", "sc", "st", "ews"},
                        "min_age": min_age,
                        "max_age": max_age,
                        "max_family_income": income_caps[level_key],
                    },
                )
            )

    # Disability-focused scholarship variants (NSP commonly hosts disability schemes too).
    for edu in ["school", "diploma", "graduate", "postgraduate"]:
        slug = _slugify(["nsp", "disability", edu])
        schemes.append(
            Scheme(
                slug=slug,
                title=f"NSP Disability Scholarship ({edu.title()})",
                summary="Scholarship support for students with disabilities. Apply through NSP (scheme availability varies).",
                benefits=["Scholarship assistance", "Support for learning resources"],
                required_documents=["Disability certificate", "Enrollment proof", "Income certificate", "Bank details"],
                official_link=NSP_PORTAL,
                tags=["education", "student", "disability", "nsp", edu],
                eligibility={
                    "is_student": True,
                    "has_disability": True,
                    "education_level": {edu},
                    "min_age": 14,
                    "max_age": 35,
                    "max_family_income": Decimal("400000"),
                },
            )
        )

    # Additional common scholarship tracks (still typically routed via NSP in many cases).
    extra_tracks = [
        ("aicte", "AICTE Scholarship Track", {"diploma", "graduate"}, Decimal("800000")),
        ("ugc", "UGC Scholarship Track", {"graduate", "postgraduate"}, Decimal("800000")),
        ("single-girl-child", "Single Girl Child Scholarship Track", {"postgraduate"}, Decimal("800000")),
        ("north-east", "North East Scholarship Track", {"graduate", "postgraduate"}, Decimal("800000")),
        ("national-means-merit", "National Means-cum-Merit Track", {"school"}, Decimal("150000")),
    ]
    for key, title, edu_levels, cap in extra_tracks:
        schemes.append(
            Scheme(
                slug=_slugify(["nsp", key]),
                title=f"NSP {title}",
                summary="Apply through NSP. This entry represents a common scholarship track/category.",
                benefits=["Scholarship/fee support (as per scheme)", "DBT where applicable"],
                required_documents=["Enrollment proof", "Income certificate", "Aadhaar/ID", "Bank details"],
                official_link=NSP_PORTAL,
                tags=["education", "student", "scholarship", "nsp", key],
                eligibility={
                    "is_student": True,
                    "education_level": set(edu_levels),
                    "max_family_income": cap,
                    "min_age": 12,
                    "max_age": 35,
                },
            )
        )

    return schemes


def _farmer_schemes() -> list[Scheme]:
    """
    Real-world agriculture programs/portals. We link to the official portals and
    use simplified eligibility rules for demo matching.
    """
    schemes: list[Scheme] = []

    farmer_core = [
        ("pm-kisan", "PM-KISAN (Income Support)", "Income support for eligible farmer families.", PMKISAN_PORTAL),
        ("pmfby", "PMFBY (Crop Insurance)", "Crop insurance coverage under PM Fasal Bima Yojana.", PMFBY_PORTAL),
        ("soil-health-card", "Soil Health Card", "Soil testing and nutrient recommendations.", SOIL_HEALTH_PORTAL),
        ("enam", "eNAM (National Agriculture Market)", "Online trading platform for agricultural produce.", ENAM_PORTAL),
        ("agri-dbt", "DBT Agriculture Schemes Portal", "Direct benefit transfer portal for agriculture schemes.", INDIA_DBT_AGRI),
    ]

    for key, title, summary, link in farmer_core:
        schemes.append(
            Scheme(
                slug=_slugify([key]),
                title=title,
                summary=summary,
                benefits=[
                    "Access official portal for registration/application",
                    "Track status/updates where available",
                ],
                required_documents=[
                    "Farmer identity proof",
                    "Land/tenancy records (if applicable)",
                    "Bank account details",
                ],
                official_link=link,
                tags=["agriculture", "farmer", key],
                eligibility={
                    "occupation": {"farmer"},
                },
            )
        )

    # Generate additional realistic “program types” to reach a large catalog while still pointing to official portals.
    program_types = [
        ("input", "Seeds & Fertilizer Support", "Support/subsidy for agricultural inputs (as per state/season).", INDIA_SERVICES_PORTAL),
        ("equipment", "Farm Mechanization Support", "Support for tools/equipment subsidy (scheme dependent).", INDIA_SERVICES_PORTAL),
        ("irrigation", "Irrigation & Water Saving Support", "Support for irrigation/water conservation programs.", INDIA_SERVICES_PORTAL),
        ("organic", "Organic Farming Support", "Support for organic/natural farming initiatives.", INDIA_SERVICES_PORTAL),
        ("storage", "Post-harvest & Storage Support", "Support for storage/warehouse/cold-chain programs.", INDIA_SERVICES_PORTAL),
        ("fpo", "FPO / Farmer Group Support", "Support for Farmer Producer Organizations and group activities.", INDIA_SERVICES_PORTAL),
        ("horticulture", "Horticulture Support", "Support for fruits/vegetables/horticulture programs.", INDIA_SERVICES_PORTAL),
        ("dairy", "Dairy & Livestock Support", "Support for allied activities (dairy/livestock).", INDIA_SERVICES_PORTAL),
    ]

    # Create multiple variants by landholding/income/residence to improve matching variety.
    land_caps = [Decimal("1"), Decimal("2"), Decimal("5"), Decimal("10")]
    income_caps = [Decimal("300000"), Decimal("500000"), Decimal("800000")]
    rural_flags = [True, False]

    idx = 0
    for pkey, ptitle, psummary, link in program_types:
        for land in land_caps:
            for inc in income_caps:
                for rural in rural_flags:
                    idx += 1
                    slug = _slugify(["agri", pkey, f"land{str(land).replace('.', '')}", f"inc{str(inc)[:3]}", "rural" if rural else "urban"])
                    schemes.append(
                        Scheme(
                            slug=slug,
                            title=f"{ptitle} ({'Rural' if rural else 'Urban'})",
                            summary=psummary,
                            benefits=["Support/subsidy (varies by program)", "Guidance through official portal/services"],
                            required_documents=["Identity proof", "Bank details", "Land/occupation proof (as applicable)"],
                            official_link=link,
                            tags=["agriculture", "farmer", pkey, "rural" if rural else "urban"],
                            eligibility={
                                "occupation": {"farmer"},
                                "max_land_holding_acres": land,
                                "max_family_income": inc,
                                "is_rural": rural,
                            },
                        )
                    )

                    # Stop once we’ve generated enough farmer entries (~40-50 from this generator).
                    if idx >= 55:
                        return schemes

    return schemes


def all_schemes() -> list[Scheme]:
    """
    Demo registry.

    Replace/extend this with real schemes (DB, JSON, admin UI, etc.).
    """
    base = [
        Scheme(
            slug="student-scholarship-basic",
            title="Student Scholarship (Basic)",
            summary="Financial support for students from lower-income households.",
            benefits=[
                "Annual scholarship amount (varies by course)",
                "Fee reimbursement (selected cases)",
            ],
            required_documents=[
                "Student ID / admission proof",
                "Income certificate",
                "Bank account details",
            ],
            tags=["education", "student"],
            eligibility={
                "is_student": True,
                "max_family_income": Decimal("250000"),
                "min_age": 14,
                "max_age": 25,
            },
        ),
        Scheme(
            slug="women-entrepreneurship-grant",
            title="Women Entrepreneurship Grant",
            summary="Support for women starting a micro/small business.",
            benefits=[
                "Grant/seed support (up to a cap)",
                "Mentorship and training",
            ],
            required_documents=[
                "Aadhaar/ID proof",
                "Business plan (basic)",
                "Bank account details",
            ],
            tags=["women", "business"],
            eligibility={
                "gender": {"female"},
                "min_age": 18,
                "max_family_income": Decimal("600000"),
                "employment_status": {"unemployed", "self_employed"},
            },
        ),
        Scheme(
            slug="senior-citizen-pension",
            title="Senior Citizen Pension Support",
            summary="Monthly pension for eligible senior citizens.",
            benefits=[
                "Monthly pension payout",
                "Priority access to support desk",
            ],
            required_documents=[
                "Age proof",
                "Income certificate",
                "Bank passbook/cancelled cheque",
            ],
            tags=["senior", "pension"],
            eligibility={
                "min_age": 60,
                "max_family_income": Decimal("300000"),
            },
        ),
        Scheme(
            slug="farmer-input-subsidy",
            title="Farmer Input Subsidy",
            summary="Subsidy on seeds/fertilizer for eligible farmers.",
            benefits=[
                "Discount/subsidy on eligible inputs",
                "Seasonal advisory support",
            ],
            required_documents=[
                "Land record / farmer ID",
                "Bank account details",
            ],
            tags=["agriculture", "farmer"],
            eligibility={
                "occupation": {"farmer"},
                "max_land_holding_acres": Decimal("5"),
                "max_family_income": Decimal("500000"),
            },
        ),
        Scheme(
            slug="student-scholarship-disability",
            title="Disability Student Scholarship",
            summary="Support for students with disabilities from eligible households.",
            benefits=[
                "Scholarship assistance (varies by level)",
                "Support for learning resources",
            ],
            required_documents=[
                "Disability certificate",
                "Student ID / admission proof",
                "Income certificate",
            ],
            tags=["education", "student", "disability"],
            eligibility={
                "has_disability": True,
                "is_student": True,
                "education_level": {"school", "diploma", "graduate", "postgraduate"},
                "min_age": 14,
                "max_age": 30,
                "max_family_income": Decimal("400000"),
            },
        ),
        Scheme(
            slug="girls-education-scholarship",
            title="Girls Education Scholarship",
            summary="Scholarship for girls/women students in eligible categories and income brackets.",
            benefits=[
                "Education scholarship",
                "Optional fee reimbursement (selected cases)",
            ],
            required_documents=[
                "Student ID / enrollment proof",
                "Caste/category proof (if applicable)",
                "Income certificate",
            ],
            tags=["education", "women", "scholarship"],
            eligibility={
                "gender": {"female"},
                "is_student": True,
                "category": {"sc", "st", "ews", "obc"},
                "max_family_income": Decimal("350000"),
                "min_age": 14,
                "max_age": 25,
            },
        ),
        Scheme(
            slug="youth-skill-training-stipend",
            title="Youth Skill Training Stipend",
            summary="Stipend for unemployed youth undergoing approved skill training programs.",
            benefits=[
                "Training stipend",
                "Placement/training support",
            ],
            required_documents=[
                "Age proof",
                "Education proof (qualification)",
                "Employment/unemployment proof",
            ],
            tags=["employment", "skills", "youth"],
            eligibility={
                "employment_status": {"unemployed"},
                "education_level": {"diploma", "graduate", "other"},
                "min_age": 18,
                "max_age": 35,
                "max_family_income": Decimal("300000"),
            },
        ),
        Scheme(
            slug="rural-housing-assistance",
            title="Rural Housing Assistance",
            summary="Housing support for eligible rural households based on category and income.",
            benefits=[
                "Housing assistance (as per eligibility)",
                "Priority support through local facilitation",
            ],
            required_documents=[
                "Residence proof",
                "Caste/category proof (if applicable)",
                "Income certificate",
            ],
            tags=["housing", "rural", "support"],
            eligibility={
                "is_rural": True,
                "category": {"sc", "st", "ews"},
                "max_family_income": Decimal("450000"),
            },
        ),
        Scheme(
            slug="urban-self-employment-grant",
            title="Urban Self-Employment Grant",
            summary="Grant support for eligible urban residents starting or scaling self-employment.",
            benefits=[
                "Seed grant for startup expenses",
                "Mentoring and documentation support",
            ],
            required_documents=[
                "Identity proof",
                "Self-employment proof / business plan",
                "Income certificate",
            ],
            tags=["employment", "urban", "business"],
            eligibility={
                "is_rural": False,
                "occupation": {"self_employed"},
                "employment_status": {"self_employed"},
                "max_family_income": Decimal("650000"),
            },
        ),
        Scheme(
            slug="senior-citizen-disability-assist",
            title="Senior Disability Assist",
            summary="Additional support for seniors with disabilities.",
            benefits=[
                "Disability assist package",
                "Priority access to support desk",
            ],
            required_documents=[
                "Disability certificate",
                "Age proof",
                "Income certificate",
            ],
            tags=["senior", "disability", "support"],
            eligibility={
                "has_disability": True,
                "min_age": 60,
                "max_family_income": Decimal("350000"),
            },
        ),
        Scheme(
            slug="farmer-equipment-subsidy",
            title="Farmer Equipment Subsidy",
            summary="Subsidy for eligible farmers for small equipment/tools (demo program).",
            benefits=[
                "Equipment subsidy (up to a cap)",
                "Training on best practices",
            ],
            required_documents=[
                "Land record / farmer ID",
                "Income/eligibility documents",
                "Bank account details",
            ],
            tags=["agriculture", "farmer", "equipment"],
            eligibility={
                "occupation": {"farmer"},
                "max_land_holding_acres": Decimal("2"),
                "max_family_income": Decimal("550000"),
            },
        ),
        Scheme(
            slug="women-entrepreneurship-shg-support",
            title="Women SHG Support Grant",
            summary="Support grant for women-led micro-enterprises and SHG-related activities.",
            benefits=[
                "Grant/seed support",
                "Mentorship and training",
            ],
            required_documents=[
                "Identity proof",
                "Women/SHG proof (if applicable)",
                "Bank account details",
            ],
            tags=["women", "business", "micro-enterprise"],
            eligibility={
                "gender": {"female"},
                "occupation": {"self_employed"},
                "employment_status": {"self_employed", "unemployed"},
                "max_family_income": Decimal("700000"),
            },
        ),
        Scheme(
            slug="elderly-health-assistance",
            title="Elderly Health Assistance",
            summary="Assistance program for seniors with eligible age and income conditions.",
            benefits=[
                "Health assistance package",
                "Support for essential medicines",
            ],
            required_documents=[
                "Age proof",
                "Income certificate",
                "Medical records (if available)",
            ],
            tags=["senior", "health", "support"],
            eligibility={
                "min_age": 60,
                "max_family_income": Decimal("500000"),
            },
        ),
        Scheme(
            slug="employment-support-self-employed",
            title="Employment Support for Self-Employed",
            summary="Support for self-employed individuals to sustain income under eligible conditions.",
            benefits=[
                "Support package for eligible self-employed",
                "Documentation/mentoring guidance",
            ],
            required_documents=[
                "Self-employment proof",
                "Income statement",
                "Identity proof",
            ],
            tags=["employment", "self-employed", "support"],
            eligibility={
                "occupation": {"self_employed"},
                "employment_status": {"self_employed"},
                "max_family_income": Decimal("800000"),
            },
        ),
    ]

    # Large “real schemes” catalogs (students + farmers).
    return base + _student_schemes() + _farmer_schemes()


def get_scheme(slug: str) -> Scheme | None:
    for s in all_schemes():
        if s.slug == slug:
            return s
    return None


def iter_schemes() -> Iterable[Scheme]:
    yield from all_schemes()

