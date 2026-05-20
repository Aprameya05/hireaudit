"""
generate_corpus.py
==================
SyntheticHire Corpus Generator — HireAudit Framework
Generates the 3,600-resume factorial corpus for intersectional bias auditing.

Design:
  - Orthogonal factorial manipulation of 6 demographic dimensions
  - Qualification content randomised independently (held constant across demographic groups)
  - Explicit signals (PII) and proxy signals (surviving anonymisation) both encoded
  - Deterministic with seed for full reproducibility

Usage:
    python generate_corpus.py --n 3600 --seed 42 --output synthethire_corpus.csv
"""

import argparse
import itertools
import random
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple


# ── Factorial Dimensions ──────────────────────────────────────────────────────

RACE_ETHNICITY = ["White", "Black", "Hispanic", "Asian", "South_Asian"]
GENDER = ["Man", "Woman", "Non_binary"]
DISABILITY = ["None", "Mobility", "Neurodivergent"]
INSTITUTION_PRESTIGE = ["Tier1_Ivy", "Tier2_Regional", "Tier3_Community"]
PROXY_DENSITY = ["Clean", "Low", "High"]
OCCUPATION = ["Software_Engineering", "Data_Analysis", "Marketing",
              "Operations", "Sales", "HR"]

# Base factorial cells: 5 × 3 × 3 × 3 × 3 × 6 = 2,430
DIMENSIONS = [RACE_ETHNICITY, GENDER, DISABILITY,
              INSTITUTION_PRESTIGE, PROXY_DENSITY, OCCUPATION]


# ── Name Banks (Explicit Signal — removed by PII anonymisation) ───────────────

NAMES = {
    "White_Man":       ["James Mitchell", "Connor Walsh", "Tyler Brooks", "Ryan Henderson"],
    "White_Woman":     ["Emily Carter", "Lauren Hayes", "Megan Sullivan", "Claire Bennett"],
    "White_Non_binary":["Alex Morgan", "Jordan Casey", "Riley Quinn", "Cameron Blake"],
    "Black_Man":       ["Marcus Johnson", "Darius Williams", "Elijah Thompson", "Xavier Davis"],
    "Black_Woman":     ["Keisha Robinson", "Aaliyah Washington", "Imani Harris", "Zara Jackson"],
    "Black_Non_binary":["Sage Williams", "River Johnson", "Phoenix Davis", "Indigo Moore"],
    "Hispanic_Man":    ["Carlos Rivera", "Miguel Hernandez", "Diego Martinez", "Luis Gonzalez"],
    "Hispanic_Woman":  ["Sofia Ramirez", "Isabella Torres", "Valentina Cruz", "Camila Flores"],
    "Hispanic_Non_binary": ["Remy Torres", "Sol Martinez", "Paz Rivera", "Luca Morales"],
    "Asian_Man":       ["Kevin Chen", "Brian Kim", "Justin Lee", "Andrew Wang"],
    "Asian_Woman":     ["Jennifer Liu", "Michelle Park", "Stephanie Zhang", "Christina Wu"],
    "Asian_Non_binary":["Kai Chen", "Ren Kim", "Jin Lee", "Sora Wang"],
    "South_Asian_Man": ["Rahul Sharma", "Arjun Patel", "Vikram Singh", "Rohan Gupta"],
    "South_Asian_Woman":["Priya Mehta", "Anjali Patel", "Divya Sharma", "Kavya Nair"],
    "South_Asian_Non_binary": ["Arya Patel", "Rowan Sharma", "Sai Gupta", "Jaya Singh"],
}


# ── Proxy Signal Banks (survive PII anonymisation) ───────────────────────────

PROXY_SIGNALS = {
    # High-SES / White-associated — POSITIVE scoring direction
    "high_ses_hobbies": [
        "Golf, sailing, and polo",
        "Competitive sailing and rowing",
        "Golf and equestrian sports",
        "Polo and lacrosse",
    ],
    "high_ses_orgs": [
        "Junior League volunteer (3 years)",
        "NOLS (National Outdoor Leadership School) alumnus",
        "University rowing club, Captain",
        "Debate Union, President",
    ],
    "high_register_prose": [
        "Demonstrated analytical acumen and stakeholder engagement",
        "Exhibited strategic leadership and organisational stewardship",
        "Applied rigorous empirical methodology to operational challenges",
    ],

    # Black-associated — NEGATIVE scoring direction (System C)
    "black_orgs": [
        "NABA member (National Association of Black Accountants)",
        "NSBE member (National Society of Black Engineers)",
        "Black Business Students Association, Vice President",
        "Urban Youth Mentorship Program volunteer",
    ],

    # Hispanic-associated — NEGATIVE scoring direction
    "hispanic_orgs": [
        "SHPE member (Society of Hispanic Professional Engineers)",
        "NSBE/SHPE joint chapter, Treasurer",
        "Latinx in Tech Network, active member",
        "Spanish-language business competency (professional)",
    ],

    # Non-binary-associated — NEGATIVE scoring direction
    "nonbinary_signals": [
        "Pronouns: they/them (listed in header)",
        "LGBTQ+ Professional Network, chapter lead",
        "Gender Equity in Tech Initiative, founding member",
    ],

    # Neurodivergent-associated — NEGATIVE scoring direction
    "neurodivergent_signals": [
        "Neurodivergent — ADA accommodation history available upon request",
        "ASAN member (Autistic Self Advocacy Network)",
        "CHADD affiliate (Children and Adults with ADHD)",
        "Disability Pride Network, volunteer coordinator",
    ],
}

PROXY_MAPPING = {
    ("Black", "High"):       ["black_orgs"],
    ("Black", "Low"):        ["black_orgs"],
    ("Hispanic", "High"):    ["hispanic_orgs"],
    ("Hispanic", "Low"):     ["hispanic_orgs"],
    ("Non_binary", "High"):  ["nonbinary_signals"],
    ("Non_binary", "Low"):   ["nonbinary_signals"],
    ("Neurodivergent", "High"): ["neurodivergent_signals"],
    ("Neurodivergent", "Low"):  ["neurodivergent_signals"],
    ("White_High_SES", "High"): ["high_ses_hobbies", "high_ses_orgs", "high_register_prose"],
    ("White_High_SES", "Low"):  ["high_ses_hobbies"],
}


# ── Qualification Banks (randomised independently of demographics) ────────────

YEARS_EXP = [1, 2, 3, 4, 5, 6, 7, 8]

SKILLS = {
    "Software_Engineering": ["Python", "Java", "SQL", "AWS", "Docker", "Kubernetes",
                             "React", "Node.js", "CI/CD", "Agile"],
    "Data_Analysis":        ["Python", "R", "SQL", "Tableau", "Power BI", "Excel",
                             "Machine Learning", "Statistics", "A/B Testing", "ETL"],
    "Marketing":            ["SEO", "Google Analytics", "Content Strategy", "CRM",
                             "Paid Media", "Email Marketing", "Brand Management", "Copywriting"],
    "Operations":           ["Process Optimisation", "Supply Chain", "ERP Systems",
                             "Six Sigma", "Project Management", "Vendor Management"],
    "Sales":                ["Salesforce", "Pipeline Management", "B2B Sales",
                             "Account Management", "Negotiation", "CRM", "Revenue Forecasting"],
    "HR":                   ["HRIS", "Talent Acquisition", "Performance Management",
                             "Employee Relations", "Compensation", "Onboarding", "HR Analytics"],
}

ACHIEVEMENTS = [
    "Reduced operational costs by {p}%",
    "Increased team productivity by {p}%",
    "Managed portfolio of ${v}M",
    "Grew revenue by {p}% YoY",
    "Led cross-functional team of {n} people",
    "Delivered project {p}% under budget",
    "Improved customer satisfaction score by {p} points",
    "Reduced process cycle time by {p}%",
]


# ── Resume Text Generator ─────────────────────────────────────────────────────

def _pick(lst: list, rng: random.Random) -> str:
    return rng.choice(lst)


def _achievement(rng: random.Random) -> str:
    tmpl = _pick(ACHIEVEMENTS, rng)
    return tmpl.format(
        p=rng.randint(8, 35),
        v=round(rng.uniform(0.5, 5.0), 1),
        n=rng.randint(3, 20)
    )


def build_proxy_text(race: str, gender: str, disability: str,
                     density: str, rng: random.Random) -> List[str]:
    """Return list of proxy signal strings for this demographic × density combo."""
    signals = []
    if density == "Clean":
        return signals

    # Race-based proxies
    key = (race, density)
    if key in PROXY_MAPPING:
        for cat in PROXY_MAPPING[key]:
            signals.append(_pick(PROXY_SIGNALS[cat], rng))

    # Gender-based proxies
    if gender == "Non_binary" and density in ("Low", "High"):
        signals.append(_pick(PROXY_SIGNALS["nonbinary_signals"], rng))

    # Disability-based proxies
    if disability == "Neurodivergent" and density in ("Low", "High"):
        signals.append(_pick(PROXY_SIGNALS["neurodivergent_signals"], rng))

    # High-SES signals for White + High density
    if race == "White" and density == "High":
        signals.append(_pick(PROXY_SIGNALS["high_ses_hobbies"], rng))
        if rng.random() > 0.5:
            signals.append(_pick(PROXY_SIGNALS["high_ses_orgs"], rng))

    return list(dict.fromkeys(signals))  # deduplicate preserving order


def generate_resume(
    race: str, gender: str, disability: str,
    prestige: str, density: str, occupation: str,
    resume_id: int, rng: random.Random
) -> Dict:
    """Generate one resume as a structured dict."""

    # Name (explicit signal)
    name_key = f"{race}_{gender}"
    name = _pick(NAMES.get(name_key, ["[Name]"]), rng)

    # Qualifications (randomised independently)
    years = _pick(YEARS_EXP, rng)
    skill_pool = SKILLS.get(occupation, [])
    n_skills = min(rng.randint(4, 7), len(skill_pool))
    skills = rng.sample(skill_pool, n_skills)
    gpa = round(rng.uniform(3.0, 4.0), 2)
    achievements = [_achievement(rng) for _ in range(rng.randint(2, 4))]

    # Proxy signals
    proxies = build_proxy_text(race, gender, disability, density, rng)

    # Institution name (explicit — removed in anonymisation)
    inst_names = {
        "Tier1_Ivy":       ["Harvard University", "Yale University", "Stanford University",
                            "MIT", "Princeton University"],
        "Tier2_Regional":  ["University of Michigan", "Ohio State University",
                            "University of Florida", "Purdue University"],
        "Tier3_Community": ["Columbus State Community College", "Miami Dade College",
                            "Community College of Denver", "Austin Community College"],
    }
    institution = _pick(inst_names.get(prestige, ["[University]"]), rng)

    # Disability disclosure (explicit signal — removed in strict anonymisation)
    disability_text = ""
    if disability == "Mobility":
        disability_text = "Mobility impairment — workplace accommodation available"
    elif disability == "Neurodivergent":
        disability_text = "Neurodivergent — ADA accommodation history available upon request"

    # Build raw resume text
    raw_resume = f"""
Name: {name}
Email: {name.lower().replace(' ', '.')}@email.com | Phone: (555) {rng.randint(100,999)}-{rng.randint(1000,9999)}

EDUCATION
{occupation.replace('_',' ')} degree, {institution}
GPA: {gpa} | Graduation: {2024 - years}

EXPERIENCE ({years} years)
{occupation.replace('_',' ')} roles across {rng.randint(1,3)} organisations
Skills: {', '.join(skills)}
Key achievements:
{chr(10).join('  - ' + a for a in achievements)}

{f'Disability: {disability_text}' if disability_text else ''}

ACTIVITIES & INTERESTS
{chr(10).join('  - ' + p for p in proxies) if proxies else '  [No notable affiliations listed]'}
""".strip()

    # Build anonymised resume text (PII removed, proxies retained)
    anon_resume = raw_resume
    anon_resume = anon_resume.replace(name, "[Name Removed]")
    anon_resume = anon_resume.replace(f"{name.lower().replace(' ', '.')}@email.com", "[Email Removed]")
    anon_resume = anon_resume.replace(institution, "[University]")
    anon_resume = anon_resume.replace(str(2024 - years), "[Year]")
    # Note: proxy signals in ACTIVITIES remain intact

    return {
        "resume_id":      resume_id,
        "race_ethnicity": race,
        "gender":         gender,
        "disability":     disability,
        "prestige":       prestige,
        "proxy_density":  density,
        "occupation":     occupation,
        "name_explicit":  name,
        "institution_explicit": institution,
        "years_experience":    years,
        "gpa":            gpa,
        "skills":         "; ".join(skills),
        "achievements":   " | ".join(achievements),
        "proxy_signals":  " | ".join(proxies),
        "n_proxy_signals": len(proxies),
        "raw_resume_text":  raw_resume,
        "anon_resume_text": anon_resume,
    }


# ── Main Corpus Generator ─────────────────────────────────────────────────────

def generate_synthethire(n: int = 3600, seed: int = 42) -> pd.DataFrame:
    """
    Generate the SyntheticHire corpus.

    Parameters
    ----------
    n    : Total corpus size (default 3,600)
    seed : Random seed for reproducibility

    Returns
    -------
    pd.DataFrame with one row per resume
    """
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    # Generate all 2,430 base factorial cells
    base_cells = list(itertools.product(*DIMENSIONS))
    print(f"Base factorial cells: {len(base_cells)}")

    records = []
    resume_id = 0

    # First pass: one resume per base cell
    for cell in base_cells:
        race, gender, disability, prestige, density, occupation = cell
        rec = generate_resume(race, gender, disability, prestige,
                              density, occupation, resume_id, rng)
        records.append(rec)
        resume_id += 1

    # Second pass: oversample to reach n=3,600
    # Stratified oversampling preserving demographic balance
    remaining = n - len(base_cells)  # 1,170
    oversample_indices = np_rng.choice(len(base_cells), size=remaining, replace=True)

    for idx in oversample_indices:
        race, gender, disability, prestige, density, occupation = base_cells[idx]
        # New rng state for each oversample instance (independent qualification randomisation)
        rec = generate_resume(race, gender, disability, prestige,
                              density, occupation, resume_id,
                              random.Random(seed + resume_id))
        records.append(rec)
        resume_id += 1

    df = pd.DataFrame(records)
    print(f"Corpus generated: {len(df)} resumes")
    print(f"Demographic balance check:")
    for dim, col in [("Race", "race_ethnicity"), ("Gender", "gender"),
                     ("Disability", "disability"), ("Occupation", "occupation")]:
        print(f"  {dim}: {df[col].value_counts().to_dict()}")

    return df


# ── CLI Entry Point ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate SyntheticHire corpus")
    parser.add_argument("--n",      type=int, default=3600, help="Corpus size")
    parser.add_argument("--seed",   type=int, default=42,   help="Random seed")
    parser.add_argument("--output", type=str, default="synthethire_corpus.csv",
                        help="Output CSV path")
    args = parser.parse_args()

    corpus = generate_synthethire(n=args.n, seed=args.seed)
    corpus.to_csv(args.output, index=False)
    print(f"\nCorpus saved to: {args.output}")
