"""
CV Generation Pipeline
======================
Generates 25-30 realistic fake CVs as PDF files.
Uses Faker for structured data and optional LLM for richer descriptions.

Each CV includes:
- Name, photo placeholder, contact info
- Professional summary
- Work experience (2-4 roles)
- Education (1-2 entries)
- Skills (technical + soft)
- Languages
- Certifications (optional)

Run: python generate_cvs.py
"""

import os
import random
import hashlib
from io import BytesIO

from faker import Faker
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont

from config import CV_OUTPUT_DIR, NUM_CVS

fake = Faker()
Faker.seed(42)
random.seed(42)

TECH_SKILLS_POOL = [
    "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Go", "Rust",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch",
    "React", "Angular", "Vue.js", "Next.js", "Node.js", "Express.js",
    "Django", "Flask", "FastAPI", "Spring Boot",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Terraform",
    "Git", "CI/CD", "Jenkins", "GitHub Actions", "GitLab CI",
    "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy",
    "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
    "REST APIs", "GraphQL", "Microservices", "Event-Driven Architecture",
    "Agile", "Scrum", "JIRA", "Confluence",
    "Linux", "Bash", "PowerShell",
    "HTML", "CSS", "Tailwind CSS", "SASS",
    "Figma", "Adobe XD", "Photoshop",
    "Tableau", "Power BI", "Looker",
    "Apache Kafka", "RabbitMQ", "Apache Spark",
    "n8n", "Zapier", "Make (Integromat)", "Airflow",
    "LangChain", "OpenAI API", "Hugging Face", "RAG Pipelines",
    "Prompt Engineering", "Fine-tuning LLMs", "Vector Databases",
    "Pinecone", "ChromaDB", "Weaviate",
]

SOFT_SKILLS_POOL = [
    "Team Leadership", "Communication", "Problem Solving", "Critical Thinking",
    "Project Management", "Mentoring", "Stakeholder Management",
    "Presentation Skills", "Cross-functional Collaboration",
    "Adaptability", "Time Management", "Strategic Planning",
]

LANGUAGES_POOL = [
    ("English", "Native"), ("English", "Fluent"), ("English", "Professional"),
    ("Spanish", "Native"), ("Spanish", "Fluent"), ("Spanish", "Intermediate"),
    ("French", "Fluent"), ("French", "Intermediate"), ("French", "Basic"),
    ("German", "Fluent"), ("German", "Intermediate"), ("German", "Basic"),
    ("Catalan", "Native"), ("Catalan", "Fluent"),
    ("Portuguese", "Fluent"), ("Portuguese", "Intermediate"),
    ("Italian", "Intermediate"), ("Italian", "Basic"),
    ("Chinese (Mandarin)", "Intermediate"), ("Chinese (Mandarin)", "Basic"),
    ("Arabic", "Native"), ("Arabic", "Fluent"),
    ("Dutch", "Native"), ("Dutch", "Fluent"),
    ("Swedish", "Native"), ("Swedish", "Fluent"),
    ("Danish", "Fluent"), ("Danish", "Intermediate"),
    ("Japanese", "Basic"), ("Korean", "Basic"),
    ("Hindi", "Native"), ("Hindi", "Fluent"),
]

JOB_TITLES = [
    "Software Engineer", "Senior Software Engineer", "Full Stack Developer",
    "Frontend Developer", "Backend Developer", "DevOps Engineer",
    "Data Scientist", "Data Engineer", "ML Engineer", "AI Engineer",
    "Product Manager", "Project Manager", "Scrum Master",
    "UX Designer", "UI/UX Designer", "QA Engineer", "Test Automation Engineer",
    "Cloud Architect", "Solutions Architect", "System Administrator",
    "Business Analyst", "Data Analyst", "Marketing Analyst",
    "Technical Lead", "Engineering Manager", "CTO",
    "Cybersecurity Analyst", "Network Engineer", "Database Administrator",
    "AI Automation Engineer", "NLP Engineer", "Computer Vision Engineer",
    "Research Scientist", "Blockchain Developer", "Mobile Developer",
]

COMPANIES = [
    "Google", "Meta", "Amazon", "Microsoft", "Apple", "Netflix",
    "Spotify", "Shopify", "Stripe", "Airbnb", "Uber", "Lyft",
    "IBM", "Oracle", "SAP", "Salesforce", "Adobe", "Atlassian",
    "Deloitte", "McKinsey", "Accenture", "PwC", "KPMG",
    "BMW", "Siemens", "Bosch", "Volkswagen", "Philips",
    "Revolut", "N26", "Klarna", "Wise (TransferWise)",
    "DataRobot", "Palantir", "Snowflake", "Databricks",
    "CaixaBank", "BBVA", "Inditex", "Telefonica",
    "Booking.com", "TripAdvisor", "Delivery Hero",
    "Startupbootcamp", "Rocket Internet", "Glovo",
]

UNIVERSITIES = [
    ("Universitat Politecnica de Catalunya (UPC)", "Barcelona, Spain"),
    ("Universitat de Barcelona (UB)", "Barcelona, Spain"),
    ("Universitat Autonoma de Barcelona (UAB)", "Barcelona, Spain"),
    ("MIT", "Cambridge, USA"),
    ("Stanford University", "Stanford, USA"),
    ("ETH Zurich", "Zurich, Switzerland"),
    ("Technical University of Munich (TUM)", "Munich, Germany"),
    ("University of Oxford", "Oxford, UK"),
    ("University of Cambridge", "Cambridge, UK"),
    ("Imperial College London", "London, UK"),
    ("Sorbonne University", "Paris, France"),
    ("KTH Royal Institute of Technology", "Stockholm, Sweden"),
    ("TU Delft", "Delft, Netherlands"),
    ("University of Copenhagen", "Copenhagen, Denmark"),
    ("IIT Bombay", "Mumbai, India"),
    ("University of Toronto", "Toronto, Canada"),
    ("National University of Singapore (NUS)", "Singapore"),
    ("Politecnico di Milano", "Milan, Italy"),
    ("EPFL", "Lausanne, Switzerland"),
    ("University of Amsterdam", "Amsterdam, Netherlands"),
]

DEGREES = [
    "BSc Computer Science", "BSc Software Engineering",
    "BSc Data Science", "BSc Information Technology",
    "BSc Electrical Engineering", "BSc Mathematics",
    "MSc Computer Science", "MSc Data Science",
    "MSc Artificial Intelligence", "MSc Machine Learning",
    "MSc Software Engineering", "MSc Cybersecurity",
    "MSc Business Analytics", "MBA",
    "PhD Computer Science", "PhD Artificial Intelligence",
]

CERTIFICATIONS = [
    "AWS Certified Solutions Architect", "AWS Certified Developer",
    "Google Cloud Professional Data Engineer",
    "Google Cloud Professional ML Engineer",
    "Azure Data Scientist Associate", "Azure AI Engineer Associate",
    "Certified Kubernetes Administrator (CKA)",
    "Certified Scrum Master (CSM)", "PMP Certification",
    "TensorFlow Developer Certificate",
    "Databricks Certified Data Engineer",
    "HashiCorp Terraform Associate",
    "CISSP", "CompTIA Security+",
    "Meta AI Engineering Professional Certificate",
    "IBM Data Science Professional Certificate",
]


def generate_avatar(name: str, size: int = 200) -> bytes:
    """Generate a simple colored avatar with initials."""
    seed = int(hashlib.md5(name.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)

    hue = rng.randint(0, 360)
    r = int(128 + 80 * (((hue) % 360) / 360))
    g = int(128 + 80 * (((hue + 120) % 360) / 360))
    b = int(128 + 80 * (((hue + 240) % 360) / 360))

    img = Image.new("RGB", (size, size), (r, g, b))
    draw = ImageDraw.Draw(img)

    initials = "".join(w[0].upper() for w in name.split()[:2])
    try:
        font = ImageFont.truetype("arial.ttf", size // 3)
    except (OSError, IOError):
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), initials, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) // 2
    y = (size - th) // 2 - bbox[1]
    draw.text((x, y), initials, fill="white", font=font)

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_experience_bullets(title: str, company: str) -> list[str]:
    """Generate realistic work experience bullet points."""
    bullet_templates = [
        f"Led cross-functional team of {{n}} engineers to deliver {{project}} on time and under budget",
        f"Designed and implemented {{tech}} microservices architecture handling {{n}}K+ requests/second",
        f"Reduced deployment time by {{pct}}% through CI/CD pipeline automation using {{tool}}",
        f"Built end-to-end {{type}} pipeline processing {{n}}M+ records daily",
        f"Mentored {{n}} junior developers, conducting code reviews and pair programming sessions",
        f"Improved system reliability to {{pct}}% uptime through monitoring and alerting infrastructure",
        f"Developed RESTful APIs serving {{n}}+ internal and external consumers",
        f"Migrated legacy monolith to {{tech}} microservices, reducing operational costs by {{pct}}%",
        f"Implemented {{type}} models achieving {{pct}}% accuracy on production workloads",
        f"Collaborated with product and design teams to deliver {{n}} user-facing features per sprint",
        f"Optimized database queries resulting in {{pct}}% reduction in page load times",
        f"Established coding standards and best practices adopted across {{n}}+ engineering teams",
        f"Automated {{type}} workflows saving {{n}}+ hours of manual work per week",
        f"Conducted A/B testing for {{n}} product features, driving {{pct}}% increase in user engagement",
        f"Architected event-driven system using {{tech}} for real-time data processing",
    ]

    techs = ["Kubernetes", "Docker", "AWS Lambda", "Apache Kafka", "Redis",
             "GraphQL", "gRPC", "Terraform", "React", "Node.js", "Python", "Go"]
    types = ["data", "ML", "ETL", "AI", "analytics", "reporting", "automation"]
    projects = ["customer platform", "payment system", "recommendation engine",
                "search service", "notification system", "analytics dashboard"]

    num_bullets = random.randint(3, 5)
    selected = random.sample(bullet_templates, num_bullets)
    bullets = []
    for template in selected:
        text = template.format(
            n=random.randint(2, 50),
            pct=random.randint(15, 95),
            tech=random.choice(techs),
            tool=random.choice(techs),
            type=random.choice(types),
            project=random.choice(projects),
        )
        bullets.append(text)
    return bullets


def generate_cv_data(idx: int) -> dict:
    """Generate structured CV data for one person."""
    name = fake.name()
    email = fake.email()
    phone = fake.phone_number()
    city = fake.city()
    country = random.choice([
        "Spain", "Germany", "UK", "France", "Netherlands",
        "Sweden", "Denmark", "USA", "Canada", "India",
        "Switzerland", "Italy", "Portugal", "Belgium",
    ])
    linkedin = f"linkedin.com/in/{name.lower().replace(' ', '-')}-{random.randint(100, 999)}"
    github = f"github.com/{name.split()[0].lower()}{random.randint(10, 99)}" if random.random() > 0.3 else None

    years_exp = random.randint(1, 15)
    current_title = random.choice(JOB_TITLES)

    summary_templates = [
        f"Results-driven {current_title} with {years_exp}+ years of experience in software development and {random.choice(['AI/ML', 'cloud computing', 'full-stack development', 'data engineering', 'DevOps'])}. Passionate about building scalable systems and solving complex problems.",
        f"Experienced {current_title} specializing in {random.choice(['distributed systems', 'machine learning', 'web applications', 'data pipelines', 'automation'])} with a track record of delivering high-impact projects at top-tier companies.",
        f"Innovative {current_title} with {years_exp} years of hands-on experience. Strong background in {random.choice(['Python/JavaScript ecosystems', 'cloud-native architectures', 'AI and NLP', 'big data technologies', 'frontend frameworks'])}. Committed to clean code and agile practices.",
    ]
    summary = random.choice(summary_templates)

    num_jobs = random.randint(2, 4)
    experience = []
    year = 2024
    for j in range(num_jobs):
        title = current_title if j == 0 else random.choice(JOB_TITLES)
        company = random.choice(COMPANIES)
        duration = random.randint(1, 4)
        end_year = year
        start_year = year - duration
        period = f"{start_year} - {'Present' if j == 0 else end_year}"
        bullets = generate_experience_bullets(title, company)
        experience.append({
            "title": title,
            "company": company,
            "period": period,
            "bullets": bullets,
        })
        year = start_year

    num_edu = random.randint(1, 2)
    education = []
    edu_year = year
    for _ in range(num_edu):
        uni, loc = random.choice(UNIVERSITIES)
        degree = random.choice(DEGREES)
        grad_year = edu_year
        education.append({
            "degree": degree,
            "university": uni,
            "location": loc,
            "year": grad_year,
        })
        edu_year -= random.randint(2, 4)

    num_tech = random.randint(6, 14)
    tech_skills = random.sample(TECH_SKILLS_POOL, num_tech)
    num_soft = random.randint(2, 5)
    soft_skills = random.sample(SOFT_SKILLS_POOL, num_soft)

    num_lang = random.randint(2, 4)
    languages = random.sample(LANGUAGES_POOL, num_lang)

    certifications = []
    if random.random() > 0.4:
        certifications = random.sample(CERTIFICATIONS, random.randint(1, 3))

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "city": city,
        "country": country,
        "linkedin": linkedin,
        "github": github,
        "summary": summary,
        "experience": experience,
        "education": education,
        "tech_skills": tech_skills,
        "soft_skills": soft_skills,
        "languages": languages,
        "certifications": certifications,
    }


class CVDocument(FPDF):
    """Custom PDF document for CV generation."""

    ACCENT = (41, 98, 255)
    DARK = (33, 33, 33)
    GRAY = (100, 100, 100)
    LIGHT_BG = (245, 247, 250)

    def header(self):
        pass

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*self.GRAY)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def add_section_title(self, title: str):
        self.ln(4)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(*self.ACCENT)
        self.cell(0, 8, title.upper(), new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*self.ACCENT)
        self.set_line_width(0.5)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)

    def add_body_text(self, text: str, bold: bool = False):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B" if bold else "", 10)
        self.set_text_color(*self.DARK)
        self.multi_cell(w=self.w - self.l_margin - self.r_margin, h=5, text=text)

    def add_gray_text(self, text: str, size: int = 9):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "", size)
        self.set_text_color(*self.GRAY)
        self.multi_cell(w=self.w - self.l_margin - self.r_margin, h=5, text=text)

    def add_bullet(self, text: str):
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*self.DARK)
        self.set_x(self.l_margin + 4)
        self.multi_cell(0, 5, "- " + text)
        self.set_x(self.l_margin)


def build_cv_pdf(data: dict, output_path: str):
    """Build a professional-looking CV PDF from structured data."""
    pdf = CVDocument()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    avatar_bytes = generate_avatar(data["name"])
    avatar_path = os.path.join(CV_OUTPUT_DIR, f"_tmp_avatar_{data['name'].replace(' ', '_')}.png")
    with open(avatar_path, "wb") as f:
        f.write(avatar_bytes)

    try:
        pdf.image(avatar_path, x=15, y=15, w=28, h=28)
    except Exception:
        pass

    pdf.set_xy(48, 15)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*CVDocument.DARK)
    pdf.cell(0, 9, data["name"])

    pdf.set_xy(48, 25)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(*CVDocument.ACCENT)
    title = data["experience"][0]["title"] if data["experience"] else "Professional"
    pdf.cell(0, 6, title)

    pdf.set_xy(48, 32)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*CVDocument.GRAY)
    contact_parts = [data["email"], data["phone"], f"{data['city']}, {data['country']}"]
    pdf.cell(0, 5, "  |  ".join(contact_parts))

    pdf.set_xy(48, 38)
    links = [data["linkedin"]]
    if data.get("github"):
        links.append(data["github"])
    pdf.cell(0, 5, "  |  ".join(links))

    pdf.set_y(50)

    pdf.add_section_title("Professional Summary")
    pdf.add_body_text(data["summary"])

    pdf.add_section_title("Work Experience")
    for job in data["experience"]:
        pdf.add_body_text(f"{job['title']}  @  {job['company']}", bold=True)
        pdf.add_gray_text(job["period"])
        pdf.ln(1)
        for bullet in job["bullets"]:
            pdf.add_bullet(bullet)
        pdf.ln(2)

    pdf.add_section_title("Education")
    for edu in data["education"]:
        pdf.add_body_text(f"{edu['degree']}", bold=True)
        pdf.add_gray_text(f"{edu['university']}, {edu['location']}  ({edu['year']})")
        pdf.ln(2)

    pdf.add_section_title("Skills")
    pdf.add_body_text("Technical: " + ", ".join(data["tech_skills"]))
    pdf.ln(1)
    pdf.add_body_text("Soft Skills: " + ", ".join(data["soft_skills"]))

    pdf.add_section_title("Languages")
    for lang, level in data["languages"]:
        pdf.add_body_text(f"{lang}: {level}")

    if data["certifications"]:
        pdf.add_section_title("Certifications")
        for cert in data["certifications"]:
            pdf.add_bullet(cert)

    pdf.output(output_path)

    if os.path.exists(avatar_path):
        os.remove(avatar_path)


def main():
    os.makedirs(CV_OUTPUT_DIR, exist_ok=True)

    print(f"Generating {NUM_CVS} CVs...")
    print(f"Output directory: {CV_OUTPUT_DIR}\n")

    generated = []
    for i in range(NUM_CVS):
        data = generate_cv_data(i)
        safe_name = data["name"].replace(" ", "_").replace(".", "")
        filename = f"CV_{i+1:02d}_{safe_name}.pdf"
        filepath = os.path.join(CV_OUTPUT_DIR, filename)

        build_cv_pdf(data, filepath)
        generated.append({"filename": filename, "name": data["name"], "title": data["experience"][0]["title"]})
        print(f"  [{i+1:02d}/{NUM_CVS}] {filename} - {data['name']} ({data['experience'][0]['title']})")

    print(f"\nDone! {len(generated)} CVs generated in {CV_OUTPUT_DIR}")
    return generated


if __name__ == "__main__":
    main()
